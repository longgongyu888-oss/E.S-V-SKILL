"""Confirm the distributed single file works without the installed directory."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from build_portable import ROOT, SKILL, BUNDLED, render


class Portable(unittest.TestCase):
    def test_rebuild_from_attachment(self):
        source = (ROOT / "E.S-V.portable.md").read_text("utf-8")
        self.assertEqual(source,render())
        listed = re.findall(r"^### ((?:assets|scripts)/[a-z_]+\.(?:html|py))\n\n" +
                            r"^````(?:python|html)\n(.*?)^````$",source,re.M|re.S)
        self.assertEqual([n for n,_ in listed],list(BUNDLED))
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for n,v in listed:
                self.assertEqual(v,(SKILL/n).read_text("utf-8"))
                path=root/n
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(v.encode("utf-8"))
            sample=source.split("### 最小可运行示范",1)[1].split("### 正文中可用的内容",1)[0]
            inputs=[json.loads(s) for s in re.findall(r"```json\n(.*?)\n```",sample,re.S)]
            self.assertEqual(len(inputs),2)
            for obj, name in zip(inputs,("lesson.json","lesson.plan.json")):
                (root/name).write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")
            dest=root/"out"
            dest.mkdir()
            cmd=[sys.executable,"-B","-X","utf8","scripts/build_course.py","lesson.json","out","--reader-only"]
            for extra in ([],["--check"]):
                proc=subprocess.run(cmd+extra,cwd=root,capture_output=True,encoding="utf-8")
                self.assertEqual(proc.returncode,0,proc.stderr)
            out=list(dest.iterdir())
            self.assertEqual(len(out),1)
            body=out[0].read_text("utf-8")
            self.assertIn("34÷50＝68%",body)
            self.assertIn('href="#Rate"',body)
            self.assertNotIn("@@",body)
            self.assertNotIn("#q=",body)

    def test_defaults_and_references(self):
        doc=(SKILL/"SKILL.md").read_text("utf-8")
        for anchor in ["course-standards","course-templates"]:
            self.assertIn(f"](references/{anchor}.md)",doc)
        for name in re.findall(r"\]\((references/[^)]+)\)",doc):
            self.assertTrue((SKILL/name).is_file())
        for phrase in ["不重复问","六个文件入口","八个查找栏目","四种自测模式","原始数据","每个设问","保留分集或时间参数","讲义优先"]:
            self.assertIn(phrase,doc)
        self.assertNotIn("](references/",render())


if __name__=="__main__":
    unittest.main()

