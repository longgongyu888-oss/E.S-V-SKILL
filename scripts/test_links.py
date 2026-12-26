"""Exercise the local lesson-link audit with tiny temporary fixtures."""
from pathlib import Path
from html import escape
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/e-s-v/scripts"))
from check_links import read, W, R  # noqa: E402

url = "https://example.org/watch?episode=17&t=52#scene"
path = "../讲义%20图.pdf#page=8"
video = dict(near="两班分别有多少人",label="怎样确定分母",url=url,kind="video")
source = dict(near="两班分别有多少人",label="统计课件",url=path,kind="source")
h = escape(url)
body = (f'<h2 id="sec">分母</h2><p>两班分别有多少人？</p>'
        f'<p><a href="{path}">统计课件</a></p>'
        f'<p><a href="{h}">怎样确定分母</a></p>'
        f'<p><a href="{h}">{h}</a></p><a href="#sec">返回</a>')


class Audit(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder = root/"文档"
        self.folder.mkdir()
        self.source = root/"讲义 图.pdf"
        self.source.touch()

    def inspect(self, content=body):
        file = self.folder/"学习.html"
        file.write_text(content, encoding="utf8")
        book = read(file)
        book.check(self.folder)
        book.placements([video, source])
        return book.errors

    def doc(self, field=False, bad=False):
        def item(label):
            if field:
                return (f'<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                        f'<w:r><w:instrText> HYPERLINK "{h}" </w:instrText></w:r>'
                        f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                        f'<w:r><w:t>{label}</w:t></w:r>'
                        f'<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
            return (f'<w:p><w:hyperlink r:id="l1"><w:r><w:t>{label}</w:t>'
                    f'</w:r></w:hyperlink></w:p>')
        file = self.folder/"讲义.docx"
        with ZipFile(file,"w") as archive:
            archive.writestr("word/document.xml",
                f'<w:document xmlns:w="{W[1:-1]}" xmlns:r="{R[1:-1]}"><w:body>'
                f'<w:p><w:r><w:t>两班分别有多少人？</w:t></w:r></w:p>'
                f'{item("怎样确定分母")}{item(h)}</w:body></w:document>')
            if not field and not bad:
                archive.writestr("word/_rels/document.xml.rels",
                    f'<Relationships><Relationship Id="l1" Type="{R[1:-1]}/hyperlink" '
                    f'Target="{h}" TargetMode="External"/></Relationships>')
        book = read(file)
        book.check(self.folder)
        book.placements([video])
        return book.errors

    def test_native_docx_link(self):
        self.assertEqual([],self.doc())

    def test_saved_as_hyperlink_field(self):
        self.assertEqual([],self.doc(field=True))

    def test_docx_missing_relationship(self):
        self.assertTrue(self.doc(bad=True))

    def test_html_query_fragment_and_local_destination(self):
        self.assertEqual([],self.inspect())

    def test_appendix_only(self):
        self.assertTrue(self.inspect(body.replace('<p><a href="'+h+'">怎样',
                  '<p>甲</p><p>乙</p><p>丙</p><p>附录</p><p><a href="'+h+'">怎样')))

    def test_url_plain_text(self):
        self.assertTrue(self.inspect(body.replace(f'<a href="{h}">{h}</a>', h)))

    def test_embedded_separator(self):
        self.assertTrue(self.inspect(body.replace('>'+h+'<','>'+h.replace('episode','epi\u200bsode')+'<')))

    def test_different_episode(self):
        self.assertTrue(self.inspect(body.replace('episode=17','episode=1')))

    def test_unlinked_title(self):
        self.assertTrue(self.inspect(body.replace(f'<a href="{h}">怎样确定分母</a>','怎样确定分母')))

    def test_same_line_url(self):
        self.assertTrue(self.inspect(body.replace(f'分母</a></p><p><a href="{h}">',f'分母</a> <a href="{h}">')))

    def test_delayed_url(self):
        self.assertTrue(self.inspect(body.replace(f'>{h}</a>',f'>片名</a></p><p>其他题</p><p><a href="{h}">{h}</a>')))

    def test_hidden_url(self):
        for attr in ('hidden','aria-hidden="true"','style="display: none"','style="visibility:hidden"'):
            with self.subTest(attr=attr):
                self.assertTrue(self.inspect(body.replace(f'<a href="{h}">{h}',f'<a {attr} href="{h}">{h}')))

    def test_line_break_and_button(self):
        actual=body.replace('分母</a></p><p>','分母</a><br>').replace(f'>{h}</a>',f'>{h}</a><button>复制网址</button>')
        self.assertEqual([],self.inspect(actual))

    def test_missing_bookmark(self):
        self.assertTrue(self.inspect(body.replace('id="sec"', 'id="end"')))

    def test_missing_file(self):
        self.source.unlink()
        self.assertTrue(self.inspect())

    def test_plain_page_label(self):
        self.assertTrue(self.inspect(body.replace(f'<a href="{path}">统计课件</a>', '统计课件')))


if __name__ == "__main__":
    unittest.main()
