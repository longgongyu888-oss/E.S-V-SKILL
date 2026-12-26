"""Render E.S-V's static lesson pages. No network requests or remote code."""
import base64
import html
import json
import mimetypes
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SLOT = re.compile(r"@@([A-Z_]+)@@")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def text(value, where):
    need(isinstance(value, str) and value.strip() and not re.search(
        r"@@[A-Z_]+@@|待补充|待填入|此处插入|如上例所示|详见原题|略去推导|答案略|^待定$|^TODO$", value
    ), f"{where} 缺少内容或仍有占位文字")
    return value.strip()


def seq(items, where):
    need(isinstance(items, list) and items, f"{where} 应为非空列表")
    return items


def positive(number, where):
    need(type(number) is int and number > 0, f"{where} 必须为正整数")
    return number


def esc(value):
    return html.escape(str(value), quote=True)


def js(value):
    """Escape HTML terminators even if supplied in an instructor's data."""
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def template(name, **slots):
    page = (ASSETS / (name + ".html")).read_text("utf-8")
    need(set(SLOT.findall(page)) == set(slots), f"{name} 模板与输入不一致")
    return SLOT.sub(lambda m: str(slots[m[1]]), page)


def local(folder, path):
    path = unquote(path).replace("\\", "/")
    need(path and not path.startswith("/") and not re.match(r"^[A-Za-z]:", path)
         and not re.search(r"[\x00-\x1f\x7f:]", path) and (folder / path).is_file(), f"本地资料不存在或路径不可移植 {path!r}")
    return quote(path, safe="/-._~")


def target(folder, value, web=False):
    need(value == text(value, "链接"), "链接两端不可有空白")
    need(not re.search(r"[\x00-\x1f\x7f\u200b\u00ad\ufeff]", value), "链接含控制字符")
    dest = urlsplit(value)
    if dest.scheme in ("https", "http"):
        need(dest.hostname and not dest.username and not dest.password
             and not re.search(r"[\s\\]", value) and value.startswith(("https://", "http://")),
             f"网址有误 {value}")
        _ = dest.port  # Reject a malformed or out-of-range port
        return value
    need(not web and not dest.netloc and not dest.scheme and not dest.query,
         f"需要完整 HTTP(S) 原网址或可移植相对路径 {value}")
    if not dest.path and dest.fragment:
        return "#" + dest.fragment
    if dest.fragment.startswith("page="):
        need(re.fullmatch(r"page=[1-9]\d*", dest.fragment), f"页序有误 {value}")
    return local(folder, dest.path) + ("#" + quote(unquote(dest.fragment), safe="=-._~") if dest.fragment else "")


def link(label, url):
    attr = '' if url.startswith("#") else ' target="_blank" rel="noopener noreferrer"'
    return f'<a href="{esc(url)}"{attr}>{esc(label)}</a>'


def refs(folder, items):
    out = []
    for x in items:
        need(isinstance(x, list) and len(x) == 2, "每个来源都需要名称和地址")
        out.append([text(x[0], "出处名称"), target(folder, x[1])])
    return out


def sources(folder, obj):
    return "".join("　" + link(*r) for r in refs(folder, obj.get("refs", [])))


def address(url):
    return ('<span class="copyrow">' + link(url, url)
            + '<button type="button" class="copy" aria-label="复制完整网址">复制网址</button></span>')


def table(obj):
    head = seq(obj["headers"], "表头")
    rows = seq(obj["rows"], "表格内容")
    need(all(isinstance(r, list) and len(r) == len(head) for r in rows), "表格行列数量不一致")
    def cell(t, v):
        need(isinstance(v, (int, float, str)) and str(v).strip(), "表格缺少内容，请说明空值含义")
        a = ' scope="col"' if t == 'th' else ''
        return f'<{t}{a}>{esc(v)}</{t}>'
    many = ' class="many"' if len(head) >= 5 else ''
    h = "".join(cell("th", v) for v in head)
    r = "".join("<tr>" + "".join(cell("td", v) for v in row) + "</tr>" for row in rows)
    caption = esc(text(obj["title"], "表格对象和单位"))
    return (f'<div class="grid" tabindex="0" role="region" aria-label="{caption}，窄屏可左右滑动">'
            f'<table{many}><caption>{caption}</caption><thead><tr>{h}</tr></thead><tbody>{r}</tbody></table></div>')


def figure(folder, obj):
    path = unquote(local(folder, obj["image"]))
    file = folder / path
    mime = mimetypes.guess_type(file.name)[0]
    need(mime in ("image/png", "image/jpeg", "image/gif", "image/webp", "image/svg+xml")
         and file.stat().st_size, f"缺少可显示的图像 {path}")
    # Only local, author-selected images. No active SVG code is inserted into the DOM.
    data = base64.b64encode(file.read_bytes()).decode("ascii")
    alt, title, explain = (esc(text(obj[k], k)) for k in ("alt", "caption", "read"))
    return (f'<figure><button type="button" class="enlarge" aria-label="放大配图 · {alt}">'
            f'<img loading="lazy" alt="{alt}" src="data:{mime};base64,{data}"></button>'
            f'<figcaption class="caption">{title}{sources(folder, obj)}</figcaption></figure>'
            f'<p class="explain"><strong>读图　</strong>{explain}</p>')


def example(folder, item, ledger, section):
    """Keep all givens, figures and questions BEFORE any answer."""
    name = text(item["example"], "示范题名")
    given = text(item["given"], name + "的条件")
    need(not re.search(r"见上题|数据见|已知同上|请翻到|同例\s*\d|见原图", given), name + " 题面仍依赖外部资料")
    loc = sources(folder, item)
    origin = text(item["origin"], name + "的出处或改编身份")
    need(loc or item.get("demo") is True or item.get("printOnly") is True,
         name + " 缺少原资料链接。纯纸质原件须写出书目和页码，自拟题标明教学示例")
    if item.get("demo"):
        need("示例" in origin or "自拟" in origin, name + " 应注明自拟或教学示例")
    if item.get("printOnly"):
        need(re.search(r"\d+\s*页|p\.\s*\d+", origin), name + " 缺少纸书页码")
    parts = seq(item["parts"], name + "的设问")
    questions = [text(a["ask"], name + "的小问") for a in parts]
    need(len(set(questions)) == len(parts), name + " 的设问重复")
    out = [f'<div class="example"><h3>{esc(name)}</h3><p class="note">{esc(origin)}{loc}</p>',
           f'<p class="given">{esc(given)}</p>']
    if "table" in item:
        out.append(table(item["table"]))
    if "figure" in item:
        out.append(figure(folder, item["figure"]))
    def prefix(j):
        return f"（{j}）" if len(parts) > 1 else ""
    for j, ask in enumerate(questions, 1):
        out.append(f'<p class="ask"><strong>{prefix(j)}{esc(ask)}</strong></p>')
    facts = html.unescape(re.sub(r"<[^>]*>", " ", "".join(out[1:len(out)-len(parts)])))
    for j, answer in enumerate(parts, 1):
        steps = seq(answer["steps"], name + "的推理")
        why = esc(text(answer["why"], name + "的方法依据"))
        out.append(f'<p class="reason"><strong>{prefix(j)}思路　</strong>{why}</p>')
        out.extend(f'<p>{esc(text(step, name + "的推理步骤"))}</p>' for step in steps)
        out.append(f'<p class="answer"><strong>结论　</strong>{esc(text(answer["answer"], name + "的结论"))}</p>')
    change = esc(text(item["change"], name + "的条件变化和影响"))
    out.append(f'<p class="change">{change}</p></div>')
    need(name not in ledger, f"例题标题重复 {name}")
    ledger[name] = (facts, questions, section, item.get("table"), item.get("id"))
    return "\n".join(out)


def render_reader(data, folder, files):
    title = text(data["title"], "全课要回答的问题")
    course = text(data["course"], "课程名")
    full = bool(files.get("nav"))
    out = [f'<div class="mark">{esc(course)}　 /　图解讲义</div><h1 class="hero">{esc(title)}</h1>']
    out.append('<div class="readme">' + esc(text(data["guide"], "阅读提示")) + '</div>')
    if "map" in data:
        out.append(figure(folder, data["map"]))
    else:
        need(not full, "整门课必须有树状总图")
    toc, chapters, anchors, examples, videos = [], [], {}, {}, []
    terms, figures, sections = [], [], {}
    positions = {}
    if full:
        for q in data["questions"]:
            for p in q["positions"]:
                positions.setdefault(p, []).append(q["code"])
    actions = []
    if full:
        actions.append(link("导航", files["nav"]))
    if files.get("word"):
        actions.append(link("Word 版", files["word"]).replace("<a ", '<a class="wide" '))
    def add_anchor(code, number, title, where):
        need(re.fullmatch(r"[A-Za-z][\w.-]*", code, re.ASCII) and code not in anchors
             and code not in {"top", "Videos", "rail", "viewer", "track", "chapterq", "size", "toggle", "mask", "tip"},
             "定位名无效或重复 " + code)
        anchors[code] = (number, title, where)
    def render_block(block, b, section):
        if isinstance(block, str):
            return '<p>' + esc(text(block, section)) + '</p>'
        need(isinstance(block, dict), "正文应为段落或内容对象")
        kinds = [t for t in ("text", "term", "image", "example", "video", "table", "heading") if t in block]
        if "example" in block and "table" in kinds:
            kinds.remove("table")
        need(len(kinds) == 1, f"{section} 一个位置应有一种明确的内容")
        kind = kinds[0]
        value = block[kind]
        if kind == "image":
            figures.append(block["caption"])
            return figure(folder, block)
        if kind == "example":
            if "figure" in block:
                figures.append(block["figure"]["caption"])
            return example(folder, block, examples, section)
        if kind == "table":
            return table(value) + '<p class="explain">' + esc(text(block["read"], "读表说明")) + sources(folder, block) + '</p>'
        value = text(value, kind)
        if kind == "term":
            need("id" in block, value + " 需要指向定义的独立位置")
            terms.append([value, block["id"]])
            definition = text(block["definition"], value + "的定义")
            referent = text(block["referent"], value + "指向的具体对象")
            return f'<p><strong>{esc(value)}</strong>　{esc(definition)}{esc(referent)}{sources(folder, block)}</p>'
        if kind == "heading":
            return '<h3>' + esc(value) + '</h3>'
        if kind == "text":
            return '<p>' + esc(value) + sources(folder, block) + '</p>'
        url = target(folder, block["url"], web=True)
        maker, version, tip = [text(block[k], k) for k in ("publisher", "version", "watch")]
        need(value != url and ("原版" in version or "转载" in version or "译" in version), "标明原版、译版或转载并写出片名")
        backup = refs(folder, [block["backup"]])[0] if block.get("backup") else None
        if backup:
            target(folder, backup[1], web=True)
            need(backup[1] != url, "备用地址不能重复同一网址")
        pos = "Video" + str(len(videos) + 1)
        add_anchor(pos, b, value, section)
        videos.append(dict(ch=b, name=value, url=url, maker=maker, kind=version, tip=tip, pos=pos, backup=backup))
        fallback = ('<p class="webaddress portal">' + link(*backup) + '</p><p class="webaddress">' + address(backup[1]) + '</p>') if backup else ""
        return (f'<p class="clip" id="{pos}"><strong>{esc(version)}　</strong>{link(value, url)}'
                f'　{esc(maker)}。{esc(tip)}</p><p class="webaddress">{address(url)}</p>' + fallback)
    for b, chapter in enumerate(seq(data["chapters"], "章节"), 1):
        name = text(chapter["title"], "章名")
        code = "Book" + str(b)
        add_anchor(code, b, name, code)
        toc.append(f'<a href="#{code}"><span class="ord">{b:02}</span><span>{esc(name)}</span></a>')
        out.append(f'<section class="chapter" id="{code}"><h1>第 {b} 章　{esc(name)}</h1>')
        out.append('<p>' + esc(text(chapter["opening"], name + "的承接与问题")) + '</p>')
        if chapter.get("map"):
            decision = chapter["map"]
            if decision.get("requested") is not True:
                items = {text(x, "同时辨认的概念") for x in decision.get("items", [])}
                need(len(items) >= 4, name + " 章前图不满足四项同时辨认的条件")
                for prop in ("difficulty", "benefit"):
                    text(decision[prop], name + "的章前图判断")
            out.append(figure(folder, decision))
        titles = []
        for j, section in enumerate(seq(chapter["sections"], name + "各节"), 1):
            sid = section.get("id", f"Part{b}_{j}")
            st = text(section["title"], "节名")
            add_anchor(sid, b, st, sid)
            titles.append((sid, st, section.get("page")))
            out.append(f'<h2 id="{sid}">{esc(st)}</h2>')
            out.append('<p>' + esc(text(section["opening"], st + "的问题情境")) + sources(folder, section) + '</p>')
            section_keys = [sid]
            for block in seq(section["body"], st + "的讲解"):
                if isinstance(block, dict) and "id" in block:
                    section_keys.append(block["id"])
                    add_anchor(block["id"], b, block.get("example", block.get("term", st)), sid)
                    out.append(f'<span class="anchor" id="{block["id"]}"></span>')
                out.append(render_block(block, b, sid))
            out.append('<p>' + esc(text(section["conclusion"], st + "的结论")) + '</p>')
            sections[sid] = st
            exercises = dict.fromkeys(c for k in section_keys for c in positions.get(k, []))
            if exercises:
                out.append('<p class="note practice">对应练习　' + '　'.join(
                    link(c, files["quiz"] + "#q=" + quote(c)) for c in exercises) + '</p>')
        chapters.append(titles)
        out.append('<p>' + esc(text(chapter["close"], name + "的回扣和迁移")) + '</p>')
        out.append('<p class="backbar">' + link("返回目录", "#top") +
                   (link("学习导航", files["nav"]) if full else "") + '</p></section>')
    appendix = []
    if terms or videos or data.get("appendices"):
        toc.append('<div class="railname">附录与索引</div>')
    if terms:
        add_anchor("Terms", 0, "术语索引", "Terms")
        toc.append(link("术语索引", "#Terms"))
        appendix.append(["术语索引", "Terms"])
        out.append('<section class="chapter" id="Terms"><h1>术语索引</h1>')
        for name, pos in terms:
            _, _, sid = anchors[pos]
            out.append('<p>' + link(name, '#' + pos) + '　' + esc(sections.get(sid, anchors[sid][1])) + '</p>')
        out.append('<p class="backbar">' + link("返回目录", "#top") + '</p></section>')
    if videos:
        actions.insert(0, '<a href="#Videos">视频</a>')
        toc.append('<a href="#Videos">学习视频与原始网址</a>')
        appendix.append(["学习视频与原始网址", "Videos"])
        out.append('<section class="chapter" id="Videos"><h1>学习视频与原始网址</h1>')
        for v in videos:
            out.append('<p>' + link('回到第 ' + str(v["ch"]) + ' 章', '#' + v["pos"]) + '　'
                       + link(v["name"], v["url"]) + '　' + esc(v["maker"]) + " · " + esc(v["kind"])
                       + '</p><p class="webaddress">' + address(v["url"]) + '</p>')
        out.append('<p class="backbar">' + link("返回目录", "#top") + '</p></section>')
    for entry in data.get("appendices", []):
        code, name = entry["id"], text(entry["title"], "附录名")
        add_anchor(code, 0, name, code)
        appendix.append([name, code])
        toc.append(link(name, "#" + code))
        out.append(f'<section class="chapter" id="{code}"><h1>{esc(name)}</h1>')
        for block in seq(entry["body"], name):
            need(not isinstance(block, dict) or not ({"video","term","example"} & block.keys()),
                 "首次定义、课堂示范和视频先放在正文。附录请回链相应位置")
            out.append(render_block(block, 0, code))
        out.append('<p class="backbar">' + link("返回目录", "#top") + '</p></section>')
    page = template("reader", COURSE=esc(course), TITLE=esc(title), TOP="全书导图" if "map" in data else "回到开头",
                    ACTIONS="".join(actions), TOC="\n".join(toc), CONTENT="\n".join(out))
    return page, dict(anchors=anchors, videos=videos, examples=examples, chapters=chapters, appendix=appendix,
                      terms=terms, figures=figures, sections=sections,
                      titles=[c["title"] for c in data["chapters"]])
