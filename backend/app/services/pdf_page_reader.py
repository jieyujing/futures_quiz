"""Read a website-exported PDF while removing only page-index prefixes.

The site prints the page number as the first glyph of each extracted page:
"2降低持仓费", "16D.", "75A". Strip the exact expected PDF page
number at the page boundary, never arbitrary numbers inside a question.
"""
import re
from PyPDF2 import PdfReader


def extract_numbered_pdf(path: str) -> str:
    parts = []
    reader = PdfReader(path)
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        # Anchored to the first line and the expected physical page index.
        text = re.sub(r"^\s*" + str(number), "", text, count=1)
        parts.append(text)
    return "\n".join(parts)
