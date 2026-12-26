"""Regression tests for sufficient givens, traceability, cross-format consistency and publishing."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from course_sample import SCRIPTS, BOOK, HTML, NAV, TEST, URL, sample, build
from audit_course import check_word
from build_course import load, inspect_reader
from make_word import word_pages
from reader import target


class Course(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.source, cls.ledger = sample(cls.folder)
        cls.pages = build(cls.source,cls.folder,cls.ledger,preparing=True)
        cls.docs = word_pages(cls.source,cls.folder,cls.pages[HTML],False)
        for name,blob in cls.docs.items():
            (cls.folder/name).write_bytes(blob)
        for name,page in cls.pages.items():
            (cls.folder/name).write_bytes(page.encode("utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.d, self.p = deepcopy(self.source),deepcopy(self.ledger)
        self.lesson = self.d["chapters"][0]["sections"][0]
        self.ex = self.lesson["body"][2]

    def compile(self):
        return build(self.d,self.folder,self.p)

    def fails(self, msg):
        with self.assertRaisesRegex(ValueError,msg):
            self.compile()

    def test_complete(self):
        self.assertEqual(self.pages,self.compile())
        check_word(self.d,self.folder,self.pages[HTML],False,self.p)
        b=inspect_reader(self.pages[HTML],self.folder)
        self.assertEqual(2,b.adjacent_count("怎样选分母",URL))
        self.assertTrue({"Book1","Part1_1","Rate","ClassRate","Terms","Videos","Video1"} <= b.ids)
        self.assertIn('href="#Rate"',self.pages[HTML])
        for output in self.pages.values():
            self.assertNotIn("@@",output)
            self.assertNotIn("遗传学",output)
            self.assertNotIn(str(self.folder),output)

    def test_reader_without_practice(self):
        data = {k:self.d[k] for k in ("course","title","guide","chapters")}
        result=build(data,self.folder,self.p,reader_only=True)
        self.assertEqual(list(result),[HTML])
        self.assertNotIn("#q=",result[HTML])
        self.assertIn("合并两个班的结果",result[HTML])

    def test_givens_must_precede_answers(self):
        self.ex["given"]="甲班和乙班参加同一场测试，两班按相同标准判定是否通过。"
        self.ex["parts"][0]["steps"].append("每人只计一次。")
        self.fails("题面缺少")

    def test_swapped_rows(self):
        self.ex["table"]["rows"]=[["甲班",20,18],["乙班",30,16]]
        self.fails("表格行列")

    def test_swapped_headers(self):
        self.ex["table"]["headers"]=["班级","通过人数","参加人数"]
        self.fails("表头")

    def test_wrong_unit(self):
        self.ex["table"]["title"]="两班参加和通过的人数（百人）"
        self.fails("单位")

    def test_same_section_number_different_title(self):
        self.lesson["title"]="相对变化"
        self.fails("节标题")

    def test_same_total_different_marks(self):
        self.d["questions"][1]["points"]=3
        self.d["questions"][2]["points"]=2
        self.fails("各题分值")

    def test_focus_links_to_wrong_paragraph_in_section(self):
        self.d["questions"][0]["positions"]=["Rate"]
        self.fails("同一示范")

    def test_missing_part(self):
        self.ex["parts"].pop()
        self.fails("小问缺漏")

    def test_missing_whole_case(self):
        self.lesson["body"].pop(2)
        self.fails("例题与原题")

    def test_missing_reason(self):
        self.ex["parts"][0]["why"] = " "
        self.fails("方法依据")

    def test_example_source(self):
        del self.ex["demo"]
        self.fails("缺少原资料")

    def test_unexplained_term(self):
        self.lesson["body"][0]["referent"]=""
        self.fails("指向的具体对象")

    def test_term_wrong_place(self):
        self.d["terms"][0]["pos"]="ClassRate"
        self.fails("定义所在处")

    def test_toc_and_sequence(self):
        self.p["sections"].append("Part2_1")
        self.fails("节次")

    def test_missing_figure(self):
        self.lesson["body"].pop(3)
        self.fails("配图")

    def test_chapter_map_conditions(self):
        pic=self.d["chapters"][0]["map"]=deepcopy(self.d["map"])
        pic.update(items=["甲","乙","丙","丙"],difficulty="跨节",benefit="分层比较")
        self.fails("四项")
        pic["items"].append("丁")
        pic["benefit"]=""
        self.fails("章前图判断")
        pic.update(benefit="明确哪些量可以直接相加")
        self.assertIn(HTML,self.compile())

    def test_matrix_must_keep_approval(self):
        self.d["matrix"][0]["intersection"]=False
        self.fails("交集")

    def test_matrix_must_reach_example(self):
        self.d["matrix"][0]["pos"]="Rate"
        self.fails("直达完整示范")

    def test_matrix_must_match_original_slide(self):
        self.d["matrix"][0]["slides"]=[[1,"2–3"]]
        self.fails("课件页、示范")

    def test_absent_teacher_material(self):
        for k in ("matrix","corrections","photos","lectures","terms"):
            self.d.pop(k)
        self.p.update(focus=[],lecturePages=[])
        self.d["chapters"][0].update(lectures=[],focus=False)
        for q in self.d["questions"]:
            q.pop("term",None)
            q["lectures"]=[]
        out=self.compile()
        self.assertIn("本次没有老师标记的原件",out[NAV])
        self.assertIn("本次未提供课件",out[NAV])

    def test_presentation_slide_gap(self):
        self.d["lectures"][0]["spans"]=[["1","分母"],["3","分子"]]
        self.fails("缺漏")

    def test_wrong_presentation_length(self):
        self.p["lecturePages"]=[4]
        self.fails("实际页数")

    def test_no_chapter_only_links(self):
        self.d["questions"][0]["positions"]=["Book1"]
        self.fails("具体解释")

    def test_broken_source(self):
        self.d["corrections"][0]["refs"]=[["原页","no-file.pdf#page=9"]]
        self.fails("不存在")

    def test_no_placeholders(self):
        self.lesson["opening"]="此处插入本节主题"
        self.fails("占位")

    def test_incomplete_question_kinds(self):
        self.p["kinds"].append("名词解释")
        self.fails("题型")

    def test_question_table_dropped(self):
        self.d["questions"][2].pop("table")
        self.fails("题设的图表")

    def test_question_figure_reveals_solution(self):
        self.d["questions"][3]["figure"]["read"]="错误"
        self.fails("读图推理")

    def test_question_order(self):
        self.d["questions"].reverse()
        self.fails("题号与预期")

    def test_repeated_code(self):
        self.d["questions"][1]["code"]="T01"
        self.fails("重复题号")

    def test_wrong_total(self):
        self.d["examTotal"]=4
        self.fails("总分")

    def test_wrong_episode(self):
        self.lesson["body"][-1]["url"]=URL.replace("17","1")
        self.fails("片名、地址")

    def test_reject_invalid_destinations(self):
        for item in ("javascript:alert(1)","file:///a","C:/me","//server/file","https://example.org/a b",
                     "https://example.org:9999999","https://example.org/a\u200bb","\\\\somewhere\\file"):
            with self.subTest(link=item), self.assertRaises(ValueError):
                target(self.folder,item)

    def test_html_data_escaped(self):
        evil='</script><script>alert(9)</script>'
        self.d["questions"][1]["tags"]=evil
        self.d["guide"]=evil
        self.d["chapters"][0]["topic"]=evil
        for markup in self.compile().values():
            self.assertNotIn(evil,markup)

    def test_no_duplicate_keys(self):
        f=self.folder/"duplicate.json"
        f.write_bytes(b'{"chapters":[],"chapters":[]}')
        with self.assertRaisesRegex(ValueError,"重复键"):
            load(f)

    def test_docx_loss(self):
        for file,old,new in ((BOOK,"每人只计一次",""), (BOOK,"episode=17","episode=1"),
            (self.d["files"]["workbook"],"M02","M09"), (self.d["files"]["answers"],"合计参加","合计通过")):
            with self.subTest(file=file,old=old):
                path=self.folder/file
                try:
                    from io import BytesIO
                    with ZipFile(BytesIO(self.docs[file])) as src, ZipFile(path,"w") as dst:
                        for name in src.namelist():
                            data=src.read(name)
                            if name=="word/document.xml":
                                data=data.replace(old.encode(),new.encode())
                            dst.writestr(name,data)
                    with self.assertRaises(ValueError):
                        check_word(self.d,self.folder,self.pages[HTML],False,self.p)
                finally:
                    path.write_bytes(self.docs[file])

    def test_publication_check_uses_plan_and_disk(self):
        src=self.folder/"unit.json"
        src.write_text(json.dumps(self.d),encoding="utf-8")
        plan=src.with_suffix(".plan.json")
        def cli(*options):
            return subprocess.run([sys.executable,"-B","-X","utf8",str(SCRIPTS/"build_course.py"),
                                   str(src),str(self.folder),*options],capture_output=True,encoding="utf-8")
        self.assertNotEqual(cli("--check").returncode,0)
        plan.write_text(json.dumps(self.p),encoding="utf-8")
        self.assertNotEqual(cli().returncode,0)
        self.assertEqual(cli("--check").returncode,0)
        page=self.folder / NAV
        original=page.read_bytes()
        try:
            page.write_bytes(original+b"<!--changed-->")
            self.assertNotEqual(cli("--check").returncode,0)
            self.assertEqual(page.read_bytes(),original+b"<!--changed-->")
        finally:
            page.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
