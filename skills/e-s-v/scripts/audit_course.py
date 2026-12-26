"""Reopen saved teaching files. Compare their body content, links and question order."""
from collections import Counter
import re
from urllib.parse import unquote
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from check_links import Reader, W, read
from reader import need, target


def compact(text):
    return re.sub(r"\s+", "", text)


def sequence(parts, book, label):
    """Allow changes in pagination and wrapping, not dropped text, values or questions."""
    actual = compact("".join(book.blocks))
    start = 0
    for block in parts:
        key = compact(block)
        if not key:
            continue
        place = actual.find(key, start)
        need(place != -1, label + " 缺少、错序或改写了 " + block[:66])
        start = place + len(key)


def section_text(page):
    area = page.split('<main id="top">', 1)[1].split('</main>', 1)[0]
    # These two controls are unique to the screen, not part of the explanation.
    area = re.sub(r'<p class="backbar">.*?</p>|<button type="button" class="copy"[^>]*>.*?</button>', '', area)
    parser = Reader()
    parser.feed(area)
    parser.close()
    parser.flush()
    return parser.book, area.count("<img ")


def check_word(data, folder, reader, only, plan):
    """Verify all shared paragraphs, figure count, clickable sources and visible video URLs."""
    for key in (("word",) if only else ("word", "workbook", "answers")):
        if key not in data.get("files", {}) and only:
            continue
        path = folder / data["files"][key]
        doc = read(path)
        doc.check(folder)
        if plan and key in plan.get("placements", {}):
            doc.placements(plan["placements"][key])
        need(not doc.errors, path.name + "\n" + "\n".join(doc.errors[:8]))
        if key == "word":
            src, images = section_text(reader)
            sequence(src.blocks, doc, path.name)
            with ZipFile(path) as file:
                tree = ET.fromstring(file.read("word/document.xml"))
            need(sum(1 for _ in tree.iter(W+"drawing")) >= images, "Word 讲义配图数少于阅读版")
            def external(b):
                return Counter((compact(t), unquote(u)) for _, t, u in b.links if not u.startswith("#"))
            missing = external(src) - external(doc)
            need(not missing, "Word 讲义缺少可点击的对应出处或完整原址 " + str(list(missing)[:3]))
            for _, t, url in doc.links:
                if t == url and url.startswith(("http://", "https://")):
                    need(doc.on_own_line(t, url), "原网址必须单独一行 " + url)
            for title, url, _ in (plan or {}).get("videos", []):
                need(doc.adjacent_count(title, url) >= src.adjacent_count(title, url) > 0,
                     "正文与附录中的片名和原网址必须逐处相邻 " + title)
        else:
            parts = []
            actual = compact("".join(doc.blocks))
            expected_links = Counter()
            for q in data["questions"]:
                parts.append(q["code"])
                if q.get("table"):
                    t = q["table"]
                    parts.extend([t["title"], *map(str,t["headers"]), *(str(c) for row in t["rows"] for c in row)])
                if q.get("figure"):
                    parts.append(q["figure"]["caption"])
                parts.append(q["q"])
                if key == "answers":
                    parts.append(q["a"])
                    for label, url in q["refs"]:
                        expected_links[(compact(label), unquote(target(folder, url)))] += 1
                else:
                    if len(compact(q["a"])) >= 6 and compact(q["a"]) not in compact(q["q"]):
                        need(compact(q["a"]) not in actual, "题册泄露了解析 " + q["code"])
            sequence(parts, doc, path.name)
            with ZipFile(path) as file:
                tree = ET.fromstring(file.read("word/document.xml"))
            need(sum(1 for _ in tree.iter(W+"drawing")) >= sum(bool(q.get("figure")) for q in data["questions"]),
                 path.name + " 缺少题图")
            existing = Counter((compact(t), unquote(u)) for _, t, u in doc.links)
            need(not expected_links - existing, "答案与解析缺少可点击的题目来源")

