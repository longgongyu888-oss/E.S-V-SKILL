"""Optional editable DOCX outputs. Reuse the rendered paragraphs and the same question bank."""
import base64
from io import BytesIO
import re
from urllib.parse import quote

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Pt, RGBColor
from lxml import html

from reader import figure, need, refs, table


def node(tag, **fields):
    value = OxmlElement("w:" + tag)
    for k, v in fields.items():
        value.set(qn("w:"+k), str(v))
    return value


def document(title):
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = ""
    doc.core_properties.comments = ""
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin, s.bottom_margin = Cm(2), Cm(1.9)
    s.left_margin, s.right_margin = Cm(2.3), Cm(2.3)
    for name, size, color in (("Normal",11.5,"17394C"),("Title",23,"113E48"),("Heading 1",18,"143F48"),
                              ("Heading 2",15,"116860"),("Heading 3",13,"93531A"),("Caption",10,"435F68")):
        style = doc.styles[name]
        style.font.name, style.font.size = "Calibri", Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.font.italic = False
        style._element.rPr.rFonts.set(qn("w:eastAsia"),"微软雅黑" if name != "Normal" else "宋体")
        style.paragraph_format.widow_control = True
        style.paragraph_format.space_after = Pt(6)
    normal = doc.styles["Normal"]
    normal.paragraph_format.line_spacing = 1.4
    head = s.header.paragraphs[0]
    head.add_run(title).font.color.rgb = RGBColor.from_string("126760")
    foot = s.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    foot.add_run("第 ")
    foot._p.append(node("fldSimple", instr="PAGE"))
    foot.add_run(" 页")
    return doc


def hyperlink(p, caption, url, marks=None):
    h = node("hyperlink")
    if url.startswith("#"):
        h.set(qn("w:anchor"), marks[url[1:]])
    else:
        rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
        h.set(qn("r:id"),rid)
    run = p.add_run(caption)
    run.font.color.rgb = RGBColor.from_string("006966")
    run.font.underline = True
    if caption.startswith(("http://", "https://")):
        run.font.size = Pt(10)
    h.append(run._r)
    p._p.append(h)


def bookmark(p, code, number):
    first = 1 if p._p.pPr is not None else 0
    p._p.insert(first, node("bookmarkStart",id=number,name=code))
    p._p.append(node("bookmarkEnd",id=number))


def insert_image(p, img):
    data = base64.b64decode(img.attrib["src"].split(",", 1)[1])
    if img.attrib["src"].startswith("data:image/svg"):
        import pymupdf
        with pymupdf.open("svg", data) as svg:
            pg = svg[0]
            data = pg.get_pixmap(matrix=pymupdf.Matrix(1900/pg.rect.width,1900/pg.rect.width)).tobytes()
    if data[0:4] == b"RIFF" or data.startswith(b"GIF"):
        from PIL import Image
        png = BytesIO()
        with Image.open(BytesIO(data)) as picture:
            picture.save(png, "PNG")
        data = png.getvalue()
    drawing = p.add_run().add_picture(BytesIO(data),width=Cm(15.5))
    if drawing.height > Cm(17):
        drawing.width = round(drawing.width*Cm(17)/drawing.height)
        drawing.height = Cm(17)
    drawing._inline.docPr.set("descr", img.attrib["alt"])
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True


def lesson(data, page):
    """Map the same reader DOM to native headings, figures, tables, links and bookmarks."""
    main = html.fromstring(page).get_element_by_id("top")
    ids = {e.get("id"):i for i,e in enumerate(main.xpath("descendant-or-self::*[@id]"),1)}
    names = {k:k if re.fullmatch(r"[A-Za-z]\w{0,39}",k,re.ASCII) else "EsvRef"+str(i) for k,i in ids.items()}
    need(len(set(names.values()))==len(names),"Word 书签重名，请使用独立的短标识")
    doc = document(data["course"]+"　图解讲义")
    toc = [e for e in main if e.tag == "section"]
    pending = []

    def attach(p):
        for key in pending:
            bookmark(p,names[key],ids[key])
        pending.clear()

    def inline(p, e):
        if e.text:
            p.add_run(e.text)
        for a in e:
            if a.tag == "a":
                hyperlink(p,a.text_content(),a.get("href"),names)
            elif a.tag == "strong":
                p.add_run(a.text_content()).bold = True
            elif a.tag == "button":
                pass
            elif a.tag == "br":
                p.add_run().add_break()
            else:
                inline(p, a)
            if a.tail:
                p.add_run(a.tail)

    def render(e):
        tag, kind = e.tag, e.get("class","")
        if e.get("id"):
            pending.append(e.get("id"))
        if kind == "anchor":
            return
        if kind == "backbar":
            p = doc.add_paragraph()
            hyperlink(p,"返回目录","#top",names)
            return
        if tag == "section":
            for child in e:
                render(child)
            return
        if kind == "example":
            for child in e:
                render(child)
            return
        if tag == "figure":
            p = doc.add_paragraph()
            insert_image(p, e.find(".//img"))
            attach(p)
            p = doc.add_paragraph(style="Caption")
            inline(p,e.find("figcaption"))
            p.paragraph_format.keep_with_next = True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            return
        if kind == "grid":
            tab = e.find("table")
            p = doc.add_paragraph(tab.find("caption").text_content(),style="Caption")
            p.paragraph_format.keep_with_next = True
            attach(p)
            rows = tab.xpath(".//tr")
            t = doc.add_table(rows=0,cols=len(rows[0]))
            t.style="Table Grid"
            for ix, row in enumerate(rows):
                r = t.add_row()
                props = r._tr.get_or_add_trPr()
                props.append(node("cantSplit"))
                if ix == 0:
                    props.append(node("tblHeader"))
                for cell, val in zip(r.cells, row, strict=True):
                    if ix == 0:
                        cell._tc.get_or_add_tcPr().append(node("shd",fill="E4F1EE"))
                    p = cell.paragraphs[0]
                    run = p.add_run(val.text_content())
                    run.bold = ix == 0
                    run.font.size = Pt(10.5)
                    p.paragraph_format.space_after=Pt(3)
                    p.paragraph_format.space_before=Pt(3)
            return
        if tag in ("h1","h2","h3"):
            p = doc.add_heading("",level=0 if kind=="hero" else int(tag[1]))
            if tag=="h1" and re.fullmatch(r"Book\d+",e.getparent().get("id","")):
                p.paragraph_format.page_break_before = True
        else:
            p = doc.add_paragraph()
        inline(p,e)
        attach(p)
        if kind in ("mark","note","given","clip","ask","reason","practice"):
            p.paragraph_format.keep_with_next = True
        if kind in ("answer","change","explain","readme","webaddress","practice"):
            p._p.get_or_add_pPr().append(node("shd",fill="F8F1E4" if kind=="change" else "EDF5F2"))
        if kind == "webaddress":
            p.paragraph_format.keep_together = True
        if kind == "readme":
            p = doc.add_paragraph()
            p.add_run("目录　").bold=True
            for item in toc:
                hyperlink(p,item.find("h1").text_content(),"#"+item.get("id"),names)
                p.add_run("　")
            bookmark(p,names["top"],ids["top"])
    for e in main:
        render(e)
    need(not pending, "存在未附到正文的 Word 书签")
    return doc


def question_media(doc, q, folder):
    if q.get("table"):
        tab = html.fromstring(table(q["table"])).find("table")
        doc.add_paragraph(tab.find("caption").text_content(),style="Caption").paragraph_format.keep_with_next=True
        rows = tab.xpath(".//tr")
        t = doc.add_table(rows=0,cols=len(rows[0]))
        t.style="Table Grid"
        for i, row in enumerate(rows):
            r=t.add_row()
            props=r._tr.get_or_add_trPr()
            props.append(node("cantSplit"))
            if not i:
                props.append(node("tblHeader"))
            for cell, val in zip(r.cells,row,strict=True):
                p=cell.paragraphs[0]
                p.add_run(val.text_content()).bold=not i
                p.paragraph_format.keep_with_next=True
    if q.get("figure"):
        pic=html.fromstring(figure(folder,dict(q["figure"],read="题图")))
        insert_image(doc.add_paragraph(),pic.find(".//img"))
        doc.add_paragraph(q["figure"]["caption"],style="Caption").paragraph_format.keep_with_next=True


def exercises(data, folder, answers):
    title = data["course"] + ("　答案与解析" if answers else "　题册")
    doc = document(title)
    doc.add_heading(title,0)
    modes = {"T":"专题练习","M":"模拟卷","S":"分章自测"}
    last = ""
    reader = quote(data["files"].get("reader","01 单击阅读版.html"))
    for i,q in enumerate(data["questions"],1):
        code = q["code"]
        group = "S" if "-" in code else code[0]
        if group != last:
            heading = doc.add_heading(modes[group]+(f'　{data["examTotal"]} 分' if group=="M" else ""),1)
            if last:
                heading.paragraph_format.page_break_before = True
            last = group
        p = doc.add_heading(code+"　"+q["kind"]+(f'　{q["points"]} 分' if group=="M" else ""),2)
        bookmark(p,"Q"+code.replace("-","_"),i)
        question_media(doc,q,folder)
        for line in q["q"].splitlines():
            p = doc.add_paragraph(line)
            p.paragraph_format.keep_with_next = True
        if answers:
            p = doc.add_paragraph()
            p.add_run("解析　").bold = True
            p.add_run(q["a"])
            p = doc.add_paragraph()
            p.add_run("依据　")
            for label,url in refs(folder,q["refs"]):
                hyperlink(p,label,url)
                p.add_run("　")
            for j,pos in enumerate(q["positions"],1):
                hyperlink(p,"回看讲义"+(str(j) if len(q["positions"])>1 else ""),reader+"#"+pos)
                p.add_run("　")
        else:
            p = doc.add_paragraph()
            p.add_run("作答　").font.color.rgb=RGBColor.from_string("527278")
            p.paragraph_format.space_after = Pt(9 if q["kind"]=="单项选择" else 46)
    if not answers:
        p=doc.add_paragraph()
        hyperlink(p,"作答完毕后打开答案与解析", quote(data["files"]["answers"]))
    return doc


def word_pages(data, folder, page, only):
    outputs = {}
    for key in (("word",) if only else ("word","workbook","answers")):
        doc = lesson(data, page) if key == "word" else exercises(data, folder, key == "answers")
        f = BytesIO()
        doc.save(f)
        outputs[data["files"][key]] = f.getvalue()
    return outputs

