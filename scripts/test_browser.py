"""Exercise the shipped templates offline in a fresh Chromium context. No real learner data."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright
from course_sample import NAV, HTML, TEST, URL, sample, build
from make_word import word_pages

TABS = "教材与讲义 重点对照 老师重点 课件逐页查找 题号与解析 英汉互译 视频原址 订正与辨析".split()
FILES = ["单击阅读版","全书导图","Word 讲义","题册","答案与解析","互动自测"]


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        d, p = sample(cls.root)
        pages = build(d,cls.root,p,preparing=True)
        for name,blob in word_pages(d,cls.root,pages[HTML],False).items():
            (cls.root/name).write_bytes(blob)
        for name, page in pages.items():
            (cls.root/name).write_bytes(page.encode("utf-8"))
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.tmp.cleanup()

    def begin(self,width=1440):
        self.ctx = self.browser.new_context(viewport={"width":width,"height":850}, offline=True)
        self.addCleanup(self.ctx.close)
        self.ctx.set_default_timeout(3300)
        self.errors, self.online = [], []
        self.ctx.on("request", lambda r:self.online.append(r.url) if r.url.startswith(("http:","https:")) else None)
        self.ctx.on("page", lambda p:p.on("pageerror",lambda e:self.errors.append(str(e))))
        self.page = self.ctx.new_page()
        self.page.add_init_script("""Object.defineProperty(navigator,'clipboard',
            {value:{writeText:async value=>window.copied=value}})""")
        return self.page

    def goto(self, name, suf=""):
        self.page.goto((self.root/name).as_uri()+suf)
        self.fits()

    def fits(self):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
        self.assertEqual(self.errors,[])
        self.assertEqual(self.online,[])

    def test_navigation(self):
        for w in (1440,375):
            with self.subTest(width=w):
                p = self.begin(w)
                self.goto(NAV)
                self.assertEqual(p.locator("#files a").all_text_contents(),FILES)
                self.assertEqual(p.locator("#tabs button").all_text_contents(),TABS)
                self.assertTrue(p.locator("a.map").is_visible())
                self.assertEqual(p.locator("a.map").get_attribute("href"),p.locator("#files a").nth(1).get_attribute("href"))
                for a in p.locator("#files a").all():
                    f = self.root/unquote(a.get_attribute("href"))
                    self.assertTrue(f.is_file() and f.stat().st_size>100)
                for i in (0,6,2,1,3,7,4,5):
                    p.click(f'[data-tab="{i}"]')
                    self.assertNotIn("没有匹配",p.inner_text("#rows"))
                    self.assertTrue(p.inner_text("#count").startswith(("1 ","4 ")))
                    p.select_option("#pick","key")
                    self.assertNotIn("没有匹配",p.inner_text("#rows"))
                    p.fill("#search","missing-topic")
                    self.assertIn("没有匹配",p.inner_text("#rows"))
                    p.click("#reset")
                    self.assertEqual((p.input_value("#pick"),p.input_value("#search")),("",""))
                    self.fits()
                p.click('[data-tab="2"]')
                p.click('[data-photo]')
                self.assertIn("按人数合并",p.inner_text("#rows"))
                self.assertEqual(p.locator('#rows a.read').first.get_attribute("href").split("#")[-1],"ClassRate")
                with p.expect_popup() as reader:
                    p.locator('#rows a.read').first.click()
                r=reader.value
                r.wait_for_load_state()
                self.assertEqual(r.evaluate("document.querySelector(':target').id"),"ClassRate")
                self.assertIn("合并两个班",r.inner_text(".example"))
                r.close()
                p.click('[data-tab="1"]')
                p.fill("#search","2")
                self.assertIn("分母的选择",p.inner_text("#rows"))
                self.assertTrue(p.locator("#rows table a").first.get_attribute("href").endswith("#page=2"))
                p.click('[data-tab="3"]')
                p.fill("#search","M02")
                with p.expect_popup() as popup:
                    p.locator('#rows a.bq').first.click()
                qu=popup.value
                qu.wait_for_load_state()
                self.assertEqual(qu.inner_text(".code"),"M02")
                qu.close()
                p.fill("#search","T01")
                p.click('[data-term]')
                self.assertIn("pass rate",p.inner_text("#rows"))
                for mode, word in (("cn","通过率"),("en","pass rate")):
                    p.click(f'[data-word="{mode}"]')
                    self.assertNotIn(word,p.inner_text("#rows"))
                    self.assertFalse(p.locator(".term details p").is_visible())
                    p.locator(".term details summary").click()
                    self.assertIn(word,p.inner_text("#rows"))
                    self.assertTrue(p.locator(".term details p").is_visible())
                p.click('[data-tab="4"]')
                p.fill("#search","比例和人数")
                self.assertEqual(p.locator(".clip a.url").first.inner_text(),URL)
                self.assertEqual(p.locator(".clip h3 a").first.get_attribute("href"), URL)
                self.fits()

    def test_reader(self):
        for w in (1440,375):
            with self.subTest(width=w):
                p=self.begin(w)
                self.goto(HTML)
                self.assertTrue(p.locator("header a.wide").is_visible())
                if w<650:
                    p.click("#toggle")
                p.fill("#chapterq","范围")
                self.assertFalse(p.locator('#rail a[href="#Terms"]').is_visible())
                p.fill("#chapterq","")
                p.click('#rail a[href="#Book1"]')
                if w<650:
                    self.assertEqual(p.locator("#toggle").get_attribute("aria-expanded"),"false")
                sizes=[]
                for _ in range(3):
                    sizes.append(p.locator(".given").evaluate("p=>getComputedStyle(p).fontSize"))
                    p.click("#size")
                    self.fits()
                self.assertEqual(len(set(sizes)),3)
                if w>900:
                    self.assertEqual(sizes[0],"17px")
                p.locator(".enlarge").first.click()
                self.assertTrue(p.locator("#viewer").is_visible())
                p.locator("#viewer img").click()
                self.assertTrue(p.locator("#viewer img.big").is_visible())
                p.keyboard.press("Escape")
                self.assertFalse(p.locator("#viewer").is_visible())
                p.locator(".copy").first.click()
                self.assertEqual(p.evaluate("window.copied"),URL)
                self.assertEqual(p.locator("p.clip a").first.get_attribute("href"),URL)
                self.assertTrue(p.locator(".practice a").first.get_attribute("href").endswith("#q=T01"))
                p.click("#Terms a[href='#Rate']")
                p.wait_for_function("location.hash==='#Rate'")
                self.assertEqual(p.evaluate("document.querySelector(':target').id"),"Rate")
                p.evaluate("document.querySelector('#Rate').scrollIntoView({behavior:'instant'})")
                self.assertTrue(p.evaluate("document.querySelector('#Rate').getBoundingClientRect().top>=document.querySelector('header').getBoundingClientRect().bottom-1"))
                p.emulate_media(media="print")
                self.assertFalse(p.locator("header").is_visible())
                self.assertTrue(p.locator(".given").is_visible())
                self.assertEqual(self.errors,[])

    def test_quiz(self):
        for w in (1440,375):
            with self.subTest(width=w):
                p=self.begin(w)
                self.goto(TEST,"#q=T01")
                self.assertEqual(p.locator("nav button[data-mode]").count(),4)
                p.click("#check")
                self.assertIn("请先",p.inner_text("#notice"))
                self.assertFalse(p.locator(".solution").is_visible())
                p.locator('input[value="B"]').check()
                p.click("#check")
                self.assertEqual(p.inner_text("#wc"),"1")
                p.click('[data-mode=W]')
                p.locator('input[value="A"]').check()
                p.click("#check")
                p.click("#remove")
                self.assertEqual(p.inner_text("#wc"),"0")
                p.click('[data-mode=T]')
                self.assertTrue(p.locator('input[value="B"]').is_checked())
                p.click('[data-mode=S]')
                p.click(".material .enlarge")
                p.click("#picture img")
                self.assertTrue(p.locator("#picture img.big").is_visible())
                p.keyboard.press("Escape")
                p.fill("#answer","错误，需要考虑各班人数。")
                p.click("#check")
                p.click("#master")
                p.click('[data-mode=M]')
                p.locator('input[value="A"]').check()
                p.click("#nextempty")
                self.assertEqual(p.inner_text(".code"),"M02")
                self.assertIn("通过",p.inner_text(".material table"))
                p.fill("#answer","34÷50＝68%。")
                self.assertFalse(p.locator(".solution").is_visible())
                p.select_option("#kind","单项选择")
                p.select_option("#chapter","b1")
                self.assertIn("2 / 2",p.inner_text("#summary"))
                p.click("#submit")
                p.click("#confirmok")
                self.assertIn("待自评 1",p.inner_text("#summary"))
                p.select_option("#score","3")
                self.assertIn("总分 5 / 5",p.inner_text("#summary"))
                self.fits()
                p.reload()
                self.assertIn("总分 5 / 5",p.inner_text("#summary"))
                with p.expect_download() as save:
                    p.click("#outfile")
                old=Path(save.value.path()).read_bytes()
                valid=json.loads(old)
                p.click("#reset")
                p.click("#cancel")
                self.assertIn("总分 5 / 5",p.inner_text("#summary"))
                p.click("#reset")
                p.click("#confirmok")
                self.assertIn("未答 2",p.inner_text("#summary"))
                for bad in ({"ver":"another"},dict(valid, data=[]),dict(valid,wrong={"F99":True})):
                    p.set_input_files("#import",{"name":"bad.json","mimeType":"application/json","buffer":json.dumps(bad).encode()})
                    p.wait_for_selector("#confirm[open]")
                    self.assertIn("无法导入",p.inner_text("#confirm"))
                    p.keyboard.press("Escape")
                    self.assertIn("未答 2",p.inner_text("#summary"))
                p.set_input_files("#import",{"name":"good.json","mimeType":"application/json","buffer":old})
                p.click("#confirmok")
                self.assertIn("总分 5 / 5",p.inner_text("#summary"))
                self.fits()

    def test_incompatible_history_preserved(self):
        p=self.begin()
        p.add_init_script("localStorage.setItem('ESV.Ratios.v1','previous-version')")
        self.goto(TEST)
        self.assertIn("已保留",p.inner_text("#storage"))
        p.locator('input[value="B"]').check()
        self.assertEqual(p.evaluate("localStorage.getItem('ESV.Ratios.v1')"),"previous-version")

    def test_narrow_long_title(self):
        p=self.begin(320)
        title="MATHEMATICALMODELINGFORBEGINNERS统计与建模基础"
        for name in (HTML,NAV,TEST):
            with self.subTest(page=name):
                content=(self.root/name).read_text("utf-8")
                path=self.root/("long-"+name)
                path.write_text(content.replace("比例入门",title),encoding="utf-8")
                p.goto(path.as_uri())
                self.fits()
                if name==HTML:
                    for selector in ("#size","#toggle","header a.wide"):
                        self.assertTrue(p.locator(selector).is_visible())
                if name==NAV:
                    self.assertTrue(p.locator("a.map").is_visible())
                    self.assertEqual(p.locator("#tabs button:visible").count(),8)
                    self.assertEqual(p.locator("#files a:visible").count(),6)

    def test_no_storage_or_answers(self):
        p=self.begin()
        p.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
        self.goto(TEST,"#q=M01")
        self.assertIn("请导出",p.inner_text("#storage"))
        p.click("#submit")
        p.click("#confirmok")
        self.assertIn("总分 0 / 5",p.inner_text("#summary"))
        self.assertEqual(p.inner_text("#wc"),"2")
        self.fits()


if __name__ == "__main__":
    unittest.main()

