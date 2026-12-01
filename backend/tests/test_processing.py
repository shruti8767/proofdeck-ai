from io import BytesIO

import fitz
import pytest
from docx import Document

from backend.app.processing import MAX_FILE, InvalidDocument, extract


def test_pdf_pages():
    doc = fitz.open()
    for text in ("First page evidence.", "Second page evidence."):
        doc.new_page().insert_text((50, 50), text)
    parts = extract("paper.pdf", doc.tobytes())
    assert [(p.page, p.text) for p in parts] == [
        (1, "First page evidence."),
        (2, "Second page evidence."),
    ]


def test_docx_sections_and_tables():
    doc = Document()
    doc.add_heading("Operations", 1)
    doc.add_paragraph("Capacity grew in May.")
    doc.add_table(rows=1, cols=1).cell(0, 0).text = "Eight workers"
    data = BytesIO()
    doc.save(data)
    parts = extract("report.docx", data.getvalue())
    assert parts[-1].section == "Operations"
    assert parts[-1].text == "Eight workers"


def test_text_coverage():
    source = "A long source paragraph. " * 260
    parts = extract("memo.txt", ("Energy\n" + source).encode())
    assert all(p.section == "Energy" for p in parts)
    assert " ".join(p.text for p in parts) == source.strip()


@pytest.mark.parametrize(
    "name,data",
    [
        ("empty.txt", b""),
        ("spaces.txt", b"   "),
        ("bad.pdf", b"fake"),
        ("bad.docx", b"PK"),
        ("run.exe", b"test"),
        ("../escape.txt", b"test"),
        ("big.txt", b"x" * (MAX_FILE + 1)),
        ("binary.txt", b"x\x00y"),
    ],
    ids=[
        "empty",
        "spaces",
        "corrupt-pdf",
        "corrupt-docx",
        "extension",
        "path",
        "oversize",
        "binary",
    ],
)
def test_invalid(name, data):
    with pytest.raises(InvalidDocument):
        extract(name, data)
