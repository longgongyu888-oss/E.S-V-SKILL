"""Small invented course for offline regression tests. No real course material or video."""
from pathlib import Path
import struct
import sys
import zlib

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "e-s-v" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_course import build  # noqa: E402

URL = "https://example.org/lesson?episode=17&t=52#chapter"
BOOK = "01 比例讲义.docx"
NAV, HTML, TEST = "00 学习导航.html", "01 单击阅读版.html", "04 互动自测.html"


def chart():
    """An original 20×5 grid enlarged for inspection, with 68 of 100 cells shaded."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    teal, pale, white = bytes([15,105,95]), bytes([234,193,132]), b"\xff\xff\xff"
    row = lambda i: b"".join(((teal if i*20+j<68 else pale)*18+white*2) for j in range(20))
    lines = b"".join(b"\0" + (row(y//20) if y % 20 < 18 else white*400) for y in range(100))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",400,100,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(lines)) + chunk(b"IEND",b""))


def sample(folder):
    """Return the input and an independently specified expectation list in a temporary folder."""
    import pymupdf as fitz
    refs = [["课件第 1 页", "资料/比例课件.pdf#page=1"]]
    src = folder / "资料"
    src.mkdir(exist_ok=True)
    for file in ("比例课件", "示例教材"):
        with fitz.open() as doc:
            for i in range(1,4):
                doc.new_page().insert_text((60,100),f"Ratios | Test fixture | {file.encode().hex()} | {i}")
            doc.save(src / (file + ".pdf"))
    (src/"课堂记录.png").write_bytes(chart())
    (src/"格子.png").write_bytes(chart())
    # For the fixture, use locally drawn tree nodes. This is never a learner handout.
    with fitz.open() as doc:
        p = doc.new_page(width=450, height=180)
        for y, label in [(42, "各班通过率"), (130, "两班合计")]:
            p.draw_line((160,86),(246,y), color=(0.05,0.44,0.40), width=2)
            p.insert_text((257,y+6), label,fontname="china-s", fontsize=21)
        p.insert_text((12,94),"如何比较比例",fontname="china-s",fontsize=22)
        p.get_pixmap(matrix=fitz.Matrix(2,2)).save(folder/"课程导图.png")
    concept = dict(term="通过率", definition="指通过人数占参加人数的比例。", id="Rate",
                   referent="在一个班内统计时，分母是这个班参加测试的人数。",refs=refs)
    example = dict(example="合并两个班的结果", id="ClassRate", origin="自拟教学示例", demo=True,
        given="甲班和乙班参加同一场测试，每人只计一次，两班按相同标准判定是否通过。",
        table=dict(title="两班参加和通过的人数（人）",headers=["班级","参加人数","通过人数"],
                   rows=[["甲班",20,16],["乙班",30,18]]),
        parts=[dict(ask="两个班各自的通过率是多少？",why="分别用各班通过人数除以本班参加人数。",
                    steps=["甲班有 16 人通过，参加测试的有 20 人，所以 16÷20＝80%。",
                           "乙班有 18 人通过，参加测试的有 30 人，所以 18÷30＝60%。"],
                    answer="甲班通过率为 80%，乙班通过率为 60%。"),
               dict(ask="两个班合在一起的通过率是多少？",why="合并后，每个参加测试的人都只计一次。",
                    steps=["两班共有 20＋30＝50 人参加，其中 16＋18＝34 人通过。",
                           "合并通过率为 34÷50＝68%，介于两个班的通过率之间。"],
                    answer="两个班合在一起的通过率为 68%。")],
        change="如果两个班参加人数相同，直接平均两个班的通过率也能得到合并通过率。原题中乙班人数更多，直接平均所得的 70% 偏高。")
    figure = dict(image="资料/格子.png",alt="一百格中有六十八个绿色方格",caption="图 1　把比例换算为每一百人",
                  read="每格表示总体的 1%。三整行有 60 格，再加上 8 格，合计为 68%。")
    movie = dict(video="怎样选分母", url=URL, publisher="离线测试用虚构课堂", version="中文原版",
                 watch="注意分母怎样随统计范围变化。",backup=["测试目录","https://example.org/index"])
    section = dict(id="Part1_1",page=1,title="合并通过率",opening="两个班人数不同，怎样算两班合计的通过率？",
                   refs=refs,body=[concept, "先按班级统计，再观察扩大统计范围后分母如何改变。",example,figure,movie],
                   conclusion="先确定统计范围，再分别合计该范围内通过和参加的人数，最后相除。")
    chapter = dict(title="范围与比例", opening="通过人数多的班，通过率也一定更高吗？",focus=True,
                   lectures=[1],sections=[section],close="人数多时，通过人数可能更多。比较通过率还要知道各班参加了多少人。")
    def question(code,kind,q,a,**more):
        return dict(code=code,book=1,kind=kind,tags="合并比例",q=q,a=a,positions=["ClassRate"],refs=refs,lectures=[1],**more)
    questions = [
        question("T01","单项选择","20 人参加，16 人通过。通过率是多少？\nA. 80%\nB. 16%",
                 "A。16÷20＝80%。16 是通过人数，不能直接当成百分比。",term=1),
        question("M01","单项选择","30 人参加，18 人通过。通过率是多少？\nA. 60%\nB. 18%",
                 "A。18÷30＝60%。18 是通过人数。",points=2),
        question("M02","计算","甲班 20 人中有 16 人通过，乙班 30 人中有 18 人通过。两个班合在一起的通过率是多少？",
                 "合计参加 50 人得 1 分，合计通过 34 人得 1 分，算得 34÷50＝68% 再得 1 分。",points=3),
        question("01-01","判断","两个班人数不等时，直接平均各班通过率，总能得到总体的通过率。请判断并说明理由。",
                 "错误。若人数不等且两班通过率不同，总体通过率更接近人数多的那个班的通过率。")]
    questions[2]["table"]=dict(title="参加与通过人数（人）", headers=["班级","参加","通过"], rows=[["甲",20,16],["乙",30,18]])
    questions[3]["figure"]=dict(image="课程导图.png",alt="两种统计范围",caption="分班统计与合计")
    data = dict(course="比例入门",id="Ratios.v1",title="怎样比较两个班的通过率？",guide="先看总图，再从第一个问题读起。",
        map=dict(image="课程导图.png",alt="先分班再合计",caption="全课导图",read="分别找到各班和合并后的分母。"),
        files=dict(word=BOOK,workbook="02 比例题册.docx",answers="03 比例解析.docx"),
        intro="先看总图，再对照两班的统计表。",edition="独立测试样例",sourceNote="所有数字均为教学设定，视频网址仅供离线测试。",
        textbook="资料/示例教材.pdf", chapters=[chapter],
        lectures=[dict(title="比例和人数",file="资料/比例课件.pdf",pages=3,spans=[["1–2","分母的选择"],["3","按人数合并"]],focus=True)],
        photos=[dict(title="统计范围",file="资料/课堂记录.png",lectures=[1],note="独立测试图片")],
        terms=[dict(cn="通过率", en="pass rate",note="通过人数占参加人数的比例。",pos="Rate",ref=refs[0])],
        corrections=[dict(pos="ClassRate",slide=[1,1],title="合并时能否直接取平均值",
                          why="两个班人数不同且通过率不同时，直接取平均值会使人数较少的班影响过大。",kind="适用条件",refs=refs)],
        matrix=[dict(pos="ClassRate",name="按人数合并",photos=[1],slides=[[1,"1–2"]],codes=["T01","M02"],intersection=True)],
        questions=questions,examTotal=5, pages=dict(reader={"Part1_1":2,"Rate":2,"ClassRate":2},chapters={"1":[2,3]},
                            questions={"T01":[1,1],"M01":[2,2],"M02":[2,2],"01-01":[3,3]}))
    plan = dict(chapters=["范围与比例"], sections=["Part1_1"], sectionTitles={"Part1_1":"合并通过率"},
        scores={"M01":2,"M02":3}, terms=[["通过率","Rate"]],
        examples={"合并两个班的结果":dict(section="Part1_1",facts=["同一场测试","每人只计一次","相同标准","20","16","30","18"],
             asks=["各自的通过率","合在一起的通过率"],tableTitle="两班参加和通过的人数（人）",
             headers=["班级","参加人数","通过人数"],rows=[["甲班",20,16],["乙班",30,18]])},
        videos=[["怎样选分母",URL,"Part1_1"]], figures=["图 1　把比例换算为每一百人"],
        codes=["T01","M01","M02","01-01"],kinds=["单项选择","计算","判断"],lecturePages=[3],
        questionMedia={"M02":{"table":{"title":"参加与通过人数（人）","headers":["班级","参加","通过"],
                         "rows":[["甲",20,16],["乙",30,18]]}},
                       "01-01":{"figure":{"image":"课程导图.png","alt":"两种统计范围","caption":"分班统计与合计"}}},
        focus=[dict(name="按人数合并",pos="ClassRate",photos=[1],slides=[[1,"1–2"]],codes=["T01","M02"])])
    return data,plan
