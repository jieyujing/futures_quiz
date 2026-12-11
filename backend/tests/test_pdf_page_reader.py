import unittest
from unittest.mock import patch

from app.services.pdf_page_reader import extract_numbered_pdf


class FakePage:
    def __init__(self, value):
        self.value = value

    def extract_text(self):
        return self.value


class PageReaderTests(unittest.TestCase):
    def test_strip_expected_page_number_not_question_number(self):
        pages = [FakePage("") for _ in range(74)]
        pages[1] = FakePage("2降低持仓费\n")
        pages[49] = FakePage("5078.(多选题)\n")
        pages[71] = FakePage("725月1日交易\n")
        pages[73] = FakePage("74120.(选择题)\n")
        with patch("app.services.pdf_page_reader.PdfReader") as reader:
            reader.return_value.pages = pages
            text = extract_numbered_pdf("unused.pdf")
        self.assertIn("降低持仓费", text)
        self.assertIn("78.(多选题)", text)
        self.assertIn("5月1日交易", text)
        self.assertIn("120.(选择题)", text)
        self.assertNotIn("5078.", text)


if __name__ == "__main__":
    unittest.main()
