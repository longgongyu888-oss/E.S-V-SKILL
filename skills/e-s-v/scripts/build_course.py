"""Build/check the E.S-V reader, navigation and quiz in an existing delivery folder."""
import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote
from xml.etree import ElementTree as ET

from audit_course import check_word
from check_links import Reader
from reader import (esc, figure, js, link, local, need, positive, refs, render_reader, seq,
                    table, target, template, text)


def load(file):
    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs), "输入有重复键")
        return value
    return json.loads(file.read_text("utf-8-sig"), object_pairs_hook=unique)


def expected(ledger, plan):
    """Check the author's independent record against learner-visible inputs."""
    need(ledger["titles"] == plan["chapters"], "章名或顺序与材料清单不符")
    need(ledger["terms"] == plan["terms"], "概念首次定义或定位与事先列出的术语不符")
    need(ledger["figures"] == plan["figures"], "配图图题或顺序与清单不符")
    actual = [s[0] for chapter in ledger["chapters"] for s in chapter]
    need(actual == plan["sections"], "节次或顺序与原目录核对清单不符")
    if "sectionTitles" in plan:
        need(plan["sectionTitles"] == ledger["sections"], "节标题与原目录清单不同")
    need(set(ledger["examples"]) == set(plan["examples"]), "例题与原题核对清单不一致")
    for name, (given, asks, section, source_table, _) in ledger["examples"].items():
        record = plan["examples"][name]
        need(section == record["section"], name + " 放错了章节")
        if source_table or "rows" in record:
            need(source_table and source_table["rows"] == record.get("rows"), name + " 表格行列或数据与原题不符")
            need(source_table["headers"] == record.get("headers")
                 and source_table["title"] == record.get("tableTitle"), name + " 表题、表头或单位与原题不符")
        for fact in seq(record["facts"], name + "的原题条件"):
            f = text(fact, name)
            p = (r"(?<![\d.])" if f[0].isdigit() else "") + re.escape(f)
            p += (r"(?!\d|\.\d)" if f[-1].isdigit() else "")
            need(re.search(p, given), name + " 题面缺少 " + f)
        checks = seq(record["asks"], name + "的原题设问")
        need(len(checks) == len(asks) and all(text(t, name) in a for a, t in zip(asks, checks)),
             name + " 小问缺漏、错序或无法与原题相认")
    videos = [[v["name"], v["url"], ledger["anchors"][v["pos"]][2]] for v in ledger["videos"]]
    need(videos == plan["videos"], "视频片名、地址或所在节与清单不符")


def span(value):
    m = re.fullmatch(r"([1-9]\d*)(?:[–—-]([1-9]\d*))?", str(value))
    need(m, f"课件页段无效 {value}")
    a, b = int(m[1]), int(m[2] or m[1])
    need(a <= b, f"课件页段倒置 {value}")
    return a, b


def verify_document(folder, path):
    name = local(folder, path)
    doc = folder / unquote(name)
    need(doc.suffix.lower() == ".docx", f"请提供可编辑 Word 文件 {name}")
    with zipfile.ZipFile(doc) as archive:
        need(archive.testzip() is None and "word/document.xml" in archive.namelist(),
             "Word 文件有损坏 " + path)
    return name


def inspect_reader(content, folder):
    parser = Reader()
    parser.feed(content)
    parser.close()
    parser.flush()
    book = parser.book
    book.check(folder)
    need(parser.active is None, "讲义有未关闭的链接")
    need(not book.errors, "\n".join(book.errors[:10]))
    return book


def course_pages(data, folder, files, ledger):
    """Construct every index and the exercise bank from the same stable IDs."""
    key = data["id"]
    need(re.fullmatch(r"[A-Za-z0-9][a-zA-Z0-9._-]{1,70}", key), "请指定课程和题库版本标识")
    pages = data.get("pages", {})
    numbers = pages.get("reader", {})
    idx = pages.get("questions", {})
    chapters, lectures = data["chapters"], data.get("lectures", [])
    textbook = target(folder, data["textbook"]) if data.get("textbook") else ""
    if textbook:
        need("#" not in textbook, "教材文件地址单列，页码按节指定")
    def lecture_ids(obj):
        ids = obj.get("lectures", [])
        need(all(positive(i, "讲次") <= len(lectures) for i in ids), "未找到对应课件")
        return ids
    def locate(pos):
        need(pos in ledger["anchors"], "无讲义定位 " + pos)
        b, label, sid = ledger["anchors"][pos]
        need(b > 0 and sid in ledger["sections"], "必须指向正文中具体解释的位置 " + pos)
        pg = numbers.get(pos, numbers.get(sid))
        return b, label, pg, sid
    def pdf_page(i, p):
        need(positive(i, "课件号") <= len(lectures)
             and positive(p, "页码") <= lectures[i-1]["pages"], f"课件或页码越界 {i} / {p}")
    def optional(k):
        return target(folder, data[k]) if data.get(k) else ""
    ed = text(data["edition"], "本版依据")
    d = dict(titles=[], topics={}, smap={}, toc={}, focus=[], lectureFocus=[], files={},
             ct=[], slides={}, matrix=[], photo=[], ts=[], nqa={}, clips=ledger["videos"],
             questions={}, questionRefs={}, questionTerms={}, special=[], terms=[], idx=idx,
             append=ledger["appendix"], reader=files["reader"], textbook=textbook,
             pics=local(folder, data["map"]["image"]), termfile=optional("termfile"), prior=optional("prior"),
             docs=[files[k] for k in ("word", "workbook", "answers", "quiz")],
             teacherNote=data.get("teacherNote", "按老师实际标记查找重点和对应讲次。"),
             focusNote=data.get("focusNote", "可按教材章节筛选，再按讲义中的例题回顾推理过程。"),
             slideNote=data.get("slideNote", "这里按实际授课内容编排。"), aliases=[],
             missing=["", "本次未提供课件。", "本次没有老师标记的原件。", "",
                      "本次没有已核实的视频。", "本次未记录需要订正的项目。", "暂无可对照的教师重点。", "未提供双语术语。"])
    for a, b in data.get("aliases", []):
        d["aliases"].append([text(a, "检索词").lower(), text(b, "同义词").lower()])
    for i, lecture in enumerate(lectures, 1):
        d["ct"].append(text(lecture["title"], "课件名"))
        d["files"][i] = target(folder, lecture["file"])
        need("#" not in d["files"][i], "课件地址单列，页码另填")
        last = 0
        rows = []
        for part, topic in seq(lecture["spans"], "逐页主题"):
            left, right = span(part)
            need(left == last + 1, f"课件 {i} 页段有缺漏或重复，核对第 {last+1} 页")
            rows.append([str(part), text(topic, "课件页主题")])
            last = right
        need(last == positive(lecture["pages"], "课件页数"), f"课件 {i} 末页与总数不符")
        d["slides"][i] = rows
        if lecture.get("focus"):
            d["lectureFocus"].append(i)
    book_pages = {}
    for i, (chapter, sections) in enumerate(zip(chapters, ledger["chapters"], strict=True), 1):
        d["titles"].append(chapter["title"])
        d["topics"][i] = chapter.get("topic", chapter["opening"])
        d["smap"][i] = lecture_ids(chapter)
        if chapter.get("focus"):
            d["focus"].append(i)
        start, end = pages.get("chapters", {}).get(str(i), [None, None])
        if start is not None:
            need(positive(start, "讲义页") <= positive(end, "章末页"), "章节页码倒置")
        rows = []
        for sid, title, p in sections:
            if p is not None:
                positive(p, "教材页")
            need(not textbook or p, title + " 未定位教材页")
            book_pages[sid] = p
            rows.append([title, numbers.get(sid), p, sid])
        d["toc"][i] = [start, end, rows]
    for n, p in numbers.items():
        need(n in ledger["anchors"], "讲义页码缺少对应书签 " + n)
        positive(p, "讲义定位页")
    for j, photo in enumerate(data.get("photos", []), 1):
        d["photo"].append([j, text(photo["title"], "老师标记"), lecture_ids(photo),
                           target(folder, photo["file"]), photo.get("note", "")])
    for j, term in enumerate(data.get("terms", []), 1):
        b, _, page, _ = locate(term["pos"])
        cite = refs(folder, [term["ref"]])[0] if term.get("ref") else None
        need([term["cn"], term["pos"]] in ledger["terms"], "术语必须回到定义所在处 " + term["cn"])
        d["terms"].append([j, text(term["cn"], "中文名称"), text(term["en"], "英文名称"),
                           b, page, text(term["note"], "术语的具体含义"), cite, term["pos"]])
    for c in data.get("corrections", []):
        b, _, page, sid = locate(c["pos"])
        i, p = c["slide"]
        pdf_page(i, p)
        op = c.get("page", book_pages.get(sid))
        if op is not None:
            positive(op, "订正的教材页")
        d["special"].append([i, p, text(c["title"], "辨析主题"), text(c["why"], "依据与结论"),
                             page, b, text(c["kind"], "辨析类型"), refs(folder, c.get("refs", [])),
                             op, c.get("section", f"教材第 {b} 章"), c["pos"]])
    s = sum(len(x) for x in ledger["chapters"])
    d["scope"] = f"全课 {len(chapters)} 章 {s} 节。{data.get('scopeNote','')}"
    return d, ed, locate, book_pages, lecture_ids, pdf_page


def build(data, folder, plan=None, reader_only=False, preparing=False):
    name = text(data["course"], "课程名")
    raw = data.get("files", {})
    files = {}
    for k, default in (("reader", "01 单击阅读版.html"), ("nav", "00 学习导航.html"), ("quiz", "04 互动自测.html")):
        if not reader_only or k == "reader":
            file = raw.get(k, default)
            need(re.fullmatch(r'[^\\/:*?"<>|#%]+\.html', file) and not file.startswith("."),
                 k + " 必须为同一交付目录中的 HTML 文件名")
            files[k] = quote(file)
    doc_keys = ("word", "workbook", "answers")
    if reader_only:
        doc_keys = ("word",) if raw.get("word") else ()
    for k in doc_keys:
        f = raw[k]
        need(re.fullmatch(r'[^\\/:*?"<>|#%]+\.docx', f, re.I) and not f.startswith("."),
             k + " 必须为同一交付目录的 Word 文件名")
        files[k] = quote(f) if preparing else verify_document(folder, f)
    if not reader_only:
        need(len({(folder / unquote(x)).resolve() for x in files.values()}) == len(files), "成品路径不可重复")
    reader, ledger = render_reader(data, folder, files)
    if plan is not None:
        expected(ledger, plan)
    out = {unquote(files["reader"]): reader}
    if reader_only:
        if not preparing:
            inspect_reader(reader, folder)
        return out
    d, edition, locate, pages, lecture_ids, pdf_page = course_pages(data, folder, files, ledger)
    bank, sources, modes, seen = [], {}, Counter(), set()
    total = auto = 0
    for j, q in enumerate(seq(data["questions"], "练习"), 1):
        code, b = q["code"], positive(q["book"], "题目对应章")
        need(re.fullmatch(r"(?:[TM]\d{2,}|\d{2,}-\d{2,})", code) and code not in seen, "无效或重复题号 " + code)
        seen.add(code)
        mode = "S" if "-" in code else code[0]
        modes[mode] += 1
        if mode == "S":
            need(int(code.split("-")[0]) == b, code + " 章号不符")
        tag, kind, stem, answer = [text(q[k], code + k) for k in ("tags", "kind", "q", "a")]
        if kind == "单项选择":
            options = stem.splitlines()[1:]
            need(2 <= len(options) <= 4 and all(re.match(r"^" + "ABCD"[k] + r"[.．、]\s*\S", o)
                 for k, o in enumerate(options)) and answer[0] in [x[0] for x in options]
                 and len(answer) > 2, code + " 需要单行题干、顺序选项和带理由的答案")
        points = q.get("points")
        if mode == "M":
            need(type(points) in (float, int) and 0 < points <= 1000 and float(points*2).is_integer(),
                 code + " 需要可按半分计的正分值")
            total += points
            if kind == "单项选择":
                auto += points
        else:
            need(points is None, code + " 分值仅用于模拟卷")
        links = refs(folder, seq(q["refs"], code + " 出处"))
        if q.get("term"):
            need(positive(q["term"], "词表号") <= len(d["terms"]), code + " 不存在的词条")
            d["questionTerms"][code] = q["term"]
        pos = seq(q["positions"], code + " 讲义定位")
        dests = [[p, locate(p)[1]] for p in pos]
        need(any(locate(p)[0] == b for p in pos), code + " 没有指向主考章节")
        d["questions"][code] = dests
        d["questionRefs"][code] = links
        source = "、".join(n for n, _ in links)
        d["ts"].append([code, b, kind, tag, source])
        material = ""
        if q.get("table"):
            material += table(q["table"])
        if q.get("figure"):
            pic = q["figure"]
            need("read" not in pic and not pic.get("refs"), code + " 题图只呈现题设，读图推理和出处留给解析")
            markup = figure(folder, dict(pic, read="题图"))
            material += markup.split('<p class="explain">')[0]
        bank.append(dict(id=j, material=material, code=code, book=str(b), kind=kind, q=stem, a=answer, tags=tag,
                         source=source, points=points, lectures=lecture_ids(q)))
        back = [link("回看讲义 · " + label, files["reader"] + "#" + anchor) for anchor, label in dests]
        sources[code] = "　".join([link(*l) for l in links] + back)
    need(all(modes[m] for m in "TMS"), "整套题库须包含专题、模拟和分章自测")
    need(data["examTotal"] == total, "模拟卷总分与各题不一致")
    for n, chapter in enumerate(data["chapters"], 1):
        d["nqa"][n] = sum(1 for code, b, *_ in d["ts"] if b == n and "-" in code)
    for code, page in d["idx"].items():
        need(code in seen or (code.isdigit() and 1 <= int(code) <= len(data["chapters"])), "题册定位号错误")
        need(len(page) == 2 and all(positive(x, "题册或解析页码") for x in page), code + " 页码缺失")
    for m in data.get("matrix", []):
        title = text(m["name"], "重点")
        b, label, pg, sid = locate(m["pos"])
        photos = m.get("photos", [])
        need(all(positive(j, "照片号") <= len(d["photo"]) for j in photos), "无对应老师标记 " + title)
        slides = []
        for i, rg in m.get("slides", []):
            start, end = span(rg)
            pdf_page(i, end)
            slides.append([i, start, str(rg)])
        need(photos or slides, title + " 没有教师原始依据")
        overlap = bool(photos and slides)
        need(m.get("intersection", overlap) is overlap, title + " 教师与课件的交集标记不符")
        if overlap:
            related = [r for r in ledger["examples"].values() if r[2] == sid]
            need(related and any(r[4] == m["pos"] for r in related),
                 title + " 必须能直达完整示范所在处")
            if b not in d["focus"]:
                d["focus"].append(b)
            for i, _, _ in slides:
                if i not in d["lectureFocus"]:
                    d["lectureFocus"].append(i)
        codes = m.get("codes", [])
        need(set(codes) <= seen, title + " 指向不存在的题号")
        for code in codes:
            if overlap:
                need(m["pos"] in {p for p, _ in d["questions"][code]},
                     title + " 的练习未指回同一示范 " + code)
            need(any(locate(p)[3] == sid for p, _ in d["questions"][code]),
                 title + " 的题号未指回对应的讲解 " + code)
        need(codes or text(m.get("exempt"), "不出题的明确依据"), title)
        d["matrix"].append(dict(name=title, pos=m["pos"], book=b, sec=label, page=pg, photo=photos, slides=slides,
                                codes=codes, op=pages.get(sid), exempt=m.get("exempt", "")))
    if plan is not None:
        need(plan["codes"] == [x["code"] for x in bank], "题号与预期清单不符")
        if "scores" in plan:
            marks = {x["code"]: x["points"] for x in bank if x["code"].startswith("M")}
            need(plan["scores"] == marks, "模拟卷各题分值与教师原始要求不符")
        given_media = {q["code"]: {k:q[k] for k in ("table","figure") if q.get(k)}
                       for q in data["questions"] if q.get("table") or q.get("figure")}
        need(given_media == plan.get("questionMedia", {}), "练习题设的图表与清单不符")
        need(set(plan["kinds"]) <= {x["kind"] for x in bank}, "题型与指定范围不符")
        need(plan["lecturePages"] == [c["pages"] for c in data.get("lectures", [])], "课件数或实际页数与清单不同")
        focus = [{k: m.get(k, []) for k in ("name", "pos", "photos", "slides", "codes")}
                 for m in data.get("matrix", [])]
        need(plan["focus"] == focus, "重点、原图、课件页、示范或题号与独立清单不一致")
    d["matrix"].sort(key=lambda a: not (a["photo"] and a["slides"]))
    d["focus"].sort()
    d["lectureFocus"].sort()
    out[unquote(files["quiz"])] = template("quiz", BANK=js(bank), SOURCES=js(sources), COURSE=esc(name),
        T=modes["T"], M=modes["M"], S=modes["S"], TOTAL=total, AUTO=auto, MANUAL=total-auto,
        KEY=js("ESV." + data["id"]), BACKUP=js(name + "自测进度.json"), NAV=esc(files["nav"]))
    out[unquote(files["nav"])] = template("navigation", COURSE=esc(name), DATA=js(d),
        EDITION=esc(edition), INTRO=esc(text(data["intro"], "导航导语")), MAP=esc(d["pics"]),
        SOURCE_NOTE=esc(text(data["sourceNote"], "选材与核实说明")), WINDOW=re.sub("[^a-zA-Z0-9]", "", data["id"]))
    return out


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path, help="Directory for the final course, with its supporting files in place")
    parser.add_argument("--plan", type=Path, help="Independent list of sections, example facts, questions, videos and focus")
    parser.add_argument("--reader-only", action="store_true", help="Only the requested lesson, without quiz or navigation")
    parser.add_argument("--check", action="store_true", help="Read only. Compare the saved files and check local links")
    parser.add_argument("--word", action="store_true", help="Also render editable Word output from the shared course data")
    parser.add_argument("--replace", action="store_true", help="Rebuild the named HTML outputs in a staging directory")
    args = parser.parse_args()
    folder = args.folder.resolve()
    need(folder.is_dir(), "请先建立成品目录，准备好原图与资料")
    need(not (args.replace and args.check), "检查时不写入文件")
    data = load(args.source)
    plan_path = args.plan or args.source.with_suffix(".plan.json")
    plan = load(plan_path) if args.plan or plan_path.exists() else None
    need(not args.check or plan is not None, "成品核对需要事先从指定原件整理的独立清单")
    need(not (args.word and args.check), "--check 只复核已有成品，无需 --word")
    if args.word:
        need("word" in data.get("files", {}), "请指定讲义的 Word 文件名")
    outputs = build(data, folder, plan, args.reader_only, preparing=args.word)
    reader = next(iter(outputs.values()))
    if args.word:
        from make_word import word_pages
        outputs.update(word_pages(data, folder, reader, args.reader_only))
    for file, page in outputs.items():
        dest = folder / file
        need(not dest.is_symlink() and dest.resolve().parent == folder and dest.resolve() != args.source.resolve(),
             "只写入指定目录中的普通成品文件")
        if args.check:
            need(dest.read_text("utf-8") == page, "成品与当前资料不一致 " + file)
        else:
            need(args.replace or not dest.exists(), "文件已存在，先在独立目录核对修改 " + file)
    if not args.check:
        for file, page in outputs.items():
            (folder / file).write_bytes(page if isinstance(page, bytes) else page.encode("utf-8"))
    book = inspect_reader(reader, folder)
    if plan and plan.get("placements", {}).get("reader"):
        book.placements(plan["placements"]["reader"])
        need(not book.errors, "\n".join(book.errors[:10]))
    check_word(data,folder,reader,args.reader_only,plan)
    print(f"{1 if args.reader_only else 3} HTML，讲义含 {len(book.ids)} 个定位、{len(book.links)} 条链接。"
          + ("已比对独立清单。" if plan else "未提供独立清单，未检查整项遗漏。")
          + "须另查内容、版面、实际跳转及播放。")


if __name__ == "__main__":
    try:
        run()
    except ImportError as error:
        sys.exit(f"Word 导出需要安装相应依赖，见成品模板使用与验证。{error}")
    except (KeyError, TypeError, IndexError, ValueError, OSError, zipfile.BadZipFile, ET.ParseError) as error:
        sys.exit(f"检查未通过 {error}")
