"""Offline structural review for lesson links in a DOCX or static HTML file.

Run from a trusted local delivery folder. The optional JSON plan lists expected
placements. This script does not visit web sites, play media or assess teaching.
"""
import argparse
import json
import re
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def field_target(instruction):
    cmd = re.match(r'^\s*HYPERLINK\b\s*(?:"([^"]+)"|([^\\\s"][^\s]*))?',
                   instruction, re.I)
    if not cmd:
        return None
    target = cmd.group(1) or cmd.group(2) or ""
    anchor = re.search(r'\\l\s+(?:"([^"]+)"|([^\s]+))', instruction, re.I)
    if anchor:
        target += "#" + (anchor.group(1) or anchor.group(2))
    return target


class Book:
    def __init__(self):
        self.blocks = []
        self.links = []
        self.ids = set()
        self.errors = []

    def identifier(self, name):
        if name and name in self.ids:
            self.errors.append(f"duplicate destination {name!r}")
        if name:
            self.ids.add(name)

    def block(self, text, items):
        if text.strip() or items:
            self.blocks.append(text)
            self.links.extend((len(self.blocks), label, url) for label, url in items)

    def check(self, folder):
        for pos, label, url in self.links:
            msg = f"block {pos}, {label[:60]!r}"
            if not url or url == "#" or url != url.strip():
                self.errors.append(f"{msg}: missing or malformed link target")
                continue
            if url.startswith("#"):
                if unquote(url[1:]) not in self.ids:
                    self.errors.append(f"{msg}: unknown destination {url!r}")
                continue
            dest = urlsplit(url)
            if dest.scheme in ("http", "https"):
                if not dest.hostname or re.search(r'[\s\u200b\u00ad\ufeff]', url):
                    self.errors.append(f"{msg}: malformed web address {url!r}")
                if label.strip().startswith(("https://","http://")) and label.strip() != url:
                    self.errors.append(f"{msg}: displayed URL differs from target {url}")
            elif dest.scheme in ("mailto", "tel"):
                continue
            else:
                path = unquote(dest.path).replace("\\", "/")
                if dest.scheme or dest.netloc or path.startswith("/") or re.match(r"^[A-Za-z]:", path):
                    self.errors.append(f"{msg}: use a portable local path or HTTP(S) {url!r}")
                elif not path or not (folder / path).is_file():
                    self.errors.append(f"{msg}: missing local file {path!r}")
        if not self.links:
            self.errors.append("no links found in the body")

    def own_row(self, pos, url):
        return any(line.strip() in (url, url + "复制网址") for line in self.blocks[pos-1].splitlines())

    def on_own_line(self, label, url):
        return all(self.own_row(p, url) for p, t, u in self.links if t == label and u == url)

    def adjacent_count(self, title, url, allowed=None):
        """Only the next visible line qualifies. A title and URL on the same line fail."""
        locations = {p for p, t, u in self.links if t == url == u and self.own_row(p, url)}
        result = 0
        for p, t, u in self.links:
            if t.strip() != title or u != url or (allowed is not None and p not in allowed):
                continue
            current = self.blocks[p-1].splitlines()
            inline = p in locations and any(title in a and b.strip() in (url, url + "复制网址")
                                            for a, b in zip(current, current[1:]))
            if inline or (p+1 in locations and self.blocks[p].strip() in (url, url + "复制网址")):
                result += 1
        return result

    def placements(self, plan):
        if not isinstance(plan, list) or not plan:
            raise ValueError("plan must be a nonempty array")
        for i, item in enumerate(plan, 1):
            if not isinstance(item, dict) or item.get("kind") not in ("video", "source"):
                raise ValueError(f"plan item {i}: kind must be video or source")
            near, label, url = (item[k] for k in ("near", "label", "url"))
            if any(not isinstance(v, str) or not v.strip() for v in (near, label, url)):
                raise ValueError(f"plan item {i}: supply near, label and url")
            tag = f"plan {i}, {label!r}"
            pos = [j for j, block in enumerate(self.blocks, 1) if near in block]
            if len(pos) != 1:
                self.errors.append(f"{tag}: expected one context, found {len(pos)} for {near!r}")
                continue
            candidates = [(j, t, u) for j,t,u in self.links if abs(j - pos[0]) <= 3]
            titles = [j for j,t,u in candidates if t.strip() == label and u == url]
            if not titles:
                self.errors.append(f"{tag}: no nearby linked label with target {url}")
            if item["kind"] == "video":
                if not url.startswith(("https://", "http://")) or label.strip() == url:
                    self.errors.append(f"{tag}: give a distinct title and full HTTP(S) target")
                if not self.adjacent_count(label, url, titles):
                    self.errors.append(f"{tag}: missing adjacent copyable, linked full URL")


def docx(file):
    book = Book()
    with zipfile.ZipFile(file) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        name = "word/_rels/document.xml.rels"
        refs = {}
        if name in z.namelist():
            for rel in ET.fromstring(z.read(name)):
                if rel.get("Type","").endswith("/hyperlink") and rel.get("TargetMode") == "External":
                    refs[rel.get("Id")] = rel.get("Target")
    for marker in root.iter(W+"bookmarkStart"):
        book.identifier(marker.get(W+"name"))
    for paragraph in root.iter(W+"p"):
        parts, items, fields = [], [], []

        def walk(node):
            tag = node.tag
            if tag in (W+"del", W+"moveFrom", W+"p"):
                return
            if tag == W+"r" and node.find(W+"rPr/"+W+"vanish") is not None:
                return
            if tag == W+"t":
                parts.append(node.text or "")
            elif tag in (W+"br", W+"cr", W+"tab"):
                parts.append("\t" if tag==W+"tab" else "\n")
            elif tag == W+"instrText" and fields:
                fields[-1][0] += node.text or ""
            elif tag == W+"fldChar":
                event = node.get(W+"fldCharType")
                if event == "begin":
                    fields.append(["", len(parts)])
                elif event == "separate" and fields:
                    fields[-1][1] = len(parts)
                elif event == "end" and fields:
                    code, start = fields.pop()
                    target = field_target(code)
                    if target is not None:
                        items.append(("".join(parts[start:]), target))
            else:
                start = len(parts)
                for child in node:
                    walk(child)
                if tag == W+"hyperlink":
                    rid = node.get(R+"id")
                    fragment = node.get(W+"anchor") or node.get(W+"docLocation")
                    target = refs.get(rid, "")
                    if fragment and (not rid or target):
                        target += "#" + fragment
                    items.append(("".join(parts[start:]), target))
                elif tag == W+"fldSimple":
                    target = field_target(node.get(W+"instr",""))
                    if target is not None:
                        items.append(("".join(parts[start:]), target))

        for node in paragraph:
            walk(node)
        if any("HYPERLINK" in field[0].upper() for field in fields):
            book.errors.append(f"unclosed hyperlink field near {''.join(parts)[:32]!r}")
        book.block("".join(parts), items)
    return book


class Reader(HTMLParser):
    ignored = {"head", "script", "style", "template", "noscript"}
    blocks = set("p div h1 h2 h3 h4 h5 h6 article section nav aside header footer "
                 "li blockquote tr td th figure figcaption summary details main".split())

    def __init__(self):
        super().__init__()
        self.book = Book()
        self.text = ""
        self.links = []
        self.skip = []
        self.active = None

    def flush(self):
        if self.active is None:
            self.book.block(self.text, self.links)
            self.text, self.links = "", []

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        hidden = "hidden" in info or info.get("aria-hidden") == "true" or re.search(
            r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", info.get("style") or "", re.I)
        if self.skip or tag in self.ignored or hidden:
            if tag not in ("area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"):
                self.skip.append(tag)
            return
        if tag in self.blocks:
            self.flush()
        if tag == "br":
            self.text += "\n"
        self.book.identifier(info.get("id"))
        if tag == "a":
            if info.get("name") != info.get("id"):
                self.book.identifier(info.get("name"))
            if "href" in info:
                if self.active is not None:
                    self.book.errors.append("nested hyperlink")
                self.active = len(self.text), info["href"]

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
            return
        if tag == "a" and self.active is not None:
            start, url = self.active
            self.links.append((self.text[start:], url))
            self.active = None
        if tag in self.blocks:
            self.flush()

    def handle_data(self, text):
        if not self.skip:
            self.text += re.sub(r"[\r\n]+", " ", text)


def read(file):
    if file.suffix.lower() == ".docx":
        return docx(file)
    if file.suffix.lower() not in (".html", ".htm"):
        raise ValueError("expected DOCX or static HTML")
    reader = Reader()
    reader.feed(file.read_text(encoding="utf-8-sig"))
    reader.close()
    if reader.active:
        reader.book.errors.append("unclosed hyperlink")
    reader.flush()
    return reader.book


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("file", type=Path)
    args.add_argument("--plan", type=Path, help="UTF-8 JSON array of kind, near, label, url")
    options = args.parse_args()
    book = read(options.file)
    book.check(options.file.resolve().parent)
    summary = f"{len(book.links)} links, {len(book.ids)} destinations"
    if options.plan:
        plan = json.loads(options.plan.read_text(encoding="utf-8-sig"))
        book.placements(plan)
        summary += f", {len(plan)} expected placements"
    else:
        summary += ", no placement plan supplied"
    print(f"{summary}, {len(book.errors)} issues. Offline structure only.")
    for error in book.errors:
        print(error, file=sys.stderr)
    return int(bool(book.errors))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, ET.ParseError) as ex:
        print(f"Could not inspect: {ex}", file=sys.stderr)
        sys.exit(2)
