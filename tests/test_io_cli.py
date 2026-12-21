"""Readers (TXT/MD/DOCX/PDF) and the command-line interface, run as a real subprocess."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from humanizer_academic.io import read

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}

DOCX_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>مقدمة</w:t></w:r></w:p>
<w:p><w:r><w:t xml:space="preserve">تم إستخدام </w:t></w:r><w:r><w:t>المقياس.</w:t></w:r></w:p>
<w:tbl><w:tr><w:tc><w:p><w:r><w:t>M</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>4.10</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
</w:body></w:document>"""


def make_docx(path: Path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", DOCX_XML)


def hap(*args):
    return subprocess.run([sys.executable, "-m", "humanizer_academic", *args], capture_output=True, text=True,
                          encoding="utf-8", env=ENV, cwd=ROOT)


class Readers(unittest.TestCase):
    def test_docx(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.docx"
            make_docx(p)
            doc = read(p)
            self.assertIn("# مقدمة", doc.text)
            self.assertIn("تم إستخدام المقياس.", doc.text)
            self.assertIn("| M | 4.10 |", doc.text)
            self.assertTrue(doc.warnings)

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            read(Path("x.doc"))

    def test_pdf_optional(self):
        try:
            import pypdf  # noqa: F401
        except ImportError:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "a.pdf"
                p.write_bytes(b"%PDF-1.4")
                with self.assertRaises(RuntimeError):
                    read(p)
            return
        self.skipTest("pypdf installed; PDF extraction itself is not asserted (output quality varies by file).")


class CLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "a.md").write_text("تم إستخدام المقياس، t(28) = 2.20, p = .036.\n", encoding="utf-8")
        (self.d / "clean.md").write_text("تم استخدام المقياس.\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_version(self):
        r = hap("--version")
        self.assertEqual(r.returncode, 0)
        self.assertIn("3.0.0", r.stdout)

    def test_check_json_and_exit_codes(self):
        r = hap("check", str(self.d / "a.md"), "--format", "json")
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertEqual(data["findings"][0]["rule_id"], "AR_HAMZA_WASL")
        self.assertIn("limitation", data)
        self.assertEqual(hap("check", str(self.d / "clean.md")).returncode, 0)

    def test_formats(self):
        for fmt in ("text", "md", "html"):
            with self.subTest(fmt=fmt):
                r = hap("check", str(self.d / "a.md"), "--format", fmt)
                self.assertIn("AR_HAMZA_WASL", r.stdout)
        html = hap("check", str(self.d / "a.md"), "--format", "html").stdout
        self.assertIn("Content-Security-Policy", html)
        self.assertNotIn("<script", html)

    def test_docx_input(self):
        make_docx(self.d / "a.docx")
        r = hap("check", str(self.d / "a.docx"))
        self.assertIn("AR_HAMZA_WASL", r.stdout)

    def test_fix_writes_new_file_and_refuses_overwrite(self):
        src = self.d / "a.md"
        out = self.d / "a.fixed.md"
        r = hap("fix", str(src), "-o", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("استخدام", out.read_text(encoding="utf-8"))
        self.assertIn("إستخدام", src.read_text(encoding="utf-8"))
        r2 = hap("fix", str(src), "-o", str(src))
        self.assertNotEqual(r2.returncode, 0)

    def test_compare(self):
        (self.d / "b.md").write_text("تم استخدام المقياس، t(28) = 2.20, p = .360.\n", encoding="utf-8")
        r = hap("compare", str(self.d / "a.md"), str(self.d / "b.md"), "--format", "json")
        self.assertEqual(r.returncode, 1)
        self.assertTrue(json.loads(r.stdout)["integrity"]["requires_author_approval"])

    def test_bilingual(self):
        (self.d / "ar.md").write_text("بلغ حجم العينة 60 طالبًا، t(58) = 5.21, p < .001 (Smith, 2020).", encoding="utf-8")
        (self.d / "en.md").write_text("The sample comprised 62 students, t(58) = 5.21, p < .001 (Smith, 2020).", encoding="utf-8")
        r = hap("bilingual", str(self.d / "ar.md"), str(self.d / "en.md"), "--format", "json")
        data = json.loads(r.stdout)
        self.assertEqual({f["rule_id"] for f in data["findings"]}, {"BILINGUAL_NUMBER_MISMATCH"})

    def test_modes_and_rules(self):
        modes = hap("modes").stdout
        self.assertEqual(modes.count("\n            "), 13)
        self.assertIn("AR_HAMZA_QATA", hap("rules").stdout)

    def test_voice_roundtrip(self):
        (self.d / "s.txt").write_text("قد تشير النتائج إلى أثر محدود. " * 20, encoding="utf-8")
        prof = self.d / "p.json"
        self.assertEqual(hap("voice", "build", str(self.d / "s.txt"), "--profile", str(prof)).returncode, 0)
        self.assertEqual(hap("voice", "check", str(self.d / "s.txt"), "--profile", str(prof)).returncode, 0)
        self.assertEqual(hap("voice", "delete", "--profile", str(prof)).returncode, 0)
        self.assertFalse(prof.exists())

    def test_bad_input_exit_2(self):
        self.assertEqual(hap("check", str(self.d / "missing.md")).returncode, 2)
        self.assertEqual(hap("check", str(self.d / "a.md"), "--mode", "nope").returncode, 2)


if __name__ == "__main__":
    unittest.main()
