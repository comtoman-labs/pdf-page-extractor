import os
import sys
import tempfile
import unittest
from pathlib import Path

from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import QApplication
from pypdf import PdfWriter

from main import calc_render_pixel_size, parse_page_ranges, render_pdf_page_to_png


class TestPageParser(unittest.TestCase):
    def test_single_pages(self):
        pages, err = parse_page_ranges("1, 3, 5", max_pages=10)
        self.assertEqual(err, "")
        self.assertEqual(pages, [0, 2, 4])

    def test_ranges(self):
        pages, err = parse_page_ranges("2-5", max_pages=10)
        self.assertEqual(err, "")
        self.assertEqual(pages, [1, 2, 3, 4])

        pages_tilde, err_tilde = parse_page_ranges("2~4", max_pages=10)
        self.assertEqual(err_tilde, "")
        self.assertEqual(pages_tilde, [1, 2, 3])

    def test_mixed_expression(self):
        pages, err = parse_page_ranges("1, 3, 5-7, 10", max_pages=10)
        self.assertEqual(err, "")
        self.assertEqual(pages, [0, 2, 4, 5, 6, 9])

    def test_deduplication_and_sorting(self):
        # 중복 페이지는 제거되고 오름차순 정렬되어야 함
        pages, err = parse_page_ranges("5, 1, 3, 1-3", max_pages=10)
        self.assertEqual(err, "")
        self.assertEqual(pages, [0, 1, 2, 4])

    def test_whitespace_and_semicolons(self):
        pages, err = parse_page_ranges(" 1 ;  3 - 5 ; 8 ", max_pages=10)
        self.assertEqual(err, "")
        self.assertEqual(pages, [0, 2, 3, 4, 7])

    def test_out_of_bounds(self):
        pages, err = parse_page_ranges("12", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])

        pages, err = parse_page_ranges("0", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])

        pages, err = parse_page_ranges("5-15", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])

    def test_invalid_syntax(self):
        pages, err = parse_page_ranges("abc", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])

        pages, err = parse_page_ranges("5-3", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])

        pages, err = parse_page_ranges("", max_pages=10)
        self.assertNotEqual(err, "")
        self.assertEqual(pages, [])


class TestPngExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_calc_render_pixel_size(self):
        # A4 (595 x 842 pt) 기준 DPI 환산 정확도 검증
        w150, h150 = calc_render_pixel_size(595.0, 842.0, 150)
        w300, h300 = calc_render_pixel_size(595.0, 842.0, 300)
        self.assertEqual((w150, h150), (1240, 1754))
        self.assertEqual((w300, h300), (2479, 3508))

    def test_render_pdf_page_to_png_white_background(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            pdf_path = Path(td) / "sample.pdf"
            png_path = Path(td) / "sample_page_001.png"

            writer = PdfWriter()
            writer.add_blank_page(width=595, height=842)
            with open(pdf_path, "wb") as f:
                writer.write(f)

            doc = QPdfDocument()
            err = doc.load(str(pdf_path))
            self.assertEqual(err, QPdfDocument.Error.None_)

            w, h = render_pdf_page_to_png(doc, 0, 150, str(png_path))
            doc.close()
            del doc
            self.app.processEvents()

            self.assertTrue(png_path.exists())
            self.assertEqual((w, h), (1240, 1754))

            img = QImage(str(png_path))
            self.assertFalse(img.isNull())
            self.assertEqual((img.width(), img.height()), (1240, 1754))
            # 투명 배경이 검게 깨지지 않고 흰색 종이로 합성되었는지 확인
            px = img.pixelColor(10, 10)
            self.assertEqual((px.red(), px.green(), px.blue()), (255, 255, 255))


if __name__ == "__main__":
    unittest.main(verbosity=2)
