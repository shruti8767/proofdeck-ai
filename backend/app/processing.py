import re
import unicodedata
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePath

import fitz
from docx import Document as WordDocument
from .passages import sentences

MAX_FILE = 8 * 1024 * 1024
MAX_TEXT = 600_000
MAX_SEGMENTS = 1500


class InvalidDocument(ValueError):
    pass


@dataclass
class Segment:
    section: str
    text: str
    page: int | None = None


def clean_name(name):
    if (
        not name
        or len(name) > 160
        or re.search(r'[\\/<>:"|?*\x00-\x1f]', name)
        or name in (".", "..")
    ):
        raise InvalidDocument(
            "Choose a plain filename without paths or special characters."
        )
    return name


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def chunks(text, limit=1600):
    chunk = ""
    for sentence in sentences(text):
        if any(len(token) > limit for token in sentence.split()):
            raise InvalidDocument("A text token exceeds the supported segment length.")
        if chunk and len(chunk) + len(sentence) + 1 > limit:
            yield chunk
            chunk = ""
        chunk = (chunk + " " + sentence).strip()
    if chunk:
        yield chunk


def extract(name, raw):
    clean_name(name)
    if not raw or len(raw) > MAX_FILE:
        raise InvalidDocument("Choose a nonempty document up to 8 MB.")
    ext = PurePath(name).suffix.lower()
    parts = []
    length = 0

    def add(section, text, page=None):
        nonlocal length
        text = normalized(text)
        length += len(text)
        if length > MAX_TEXT:
            raise InvalidDocument(
                "Document exceeds 600,000 extracted characters. Split it into smaller files."
            )
        parts.extend(Segment(section[:200], s, page) for s in chunks(text))
        if len(parts) > MAX_SEGMENTS:
            raise InvalidDocument(
                "Document exceeds 1,500 source passages. Split it into smaller files."
            )

    try:
        if ext == ".pdf":
            if not raw.startswith(b"%PDF-"):
                raise InvalidDocument("The file lacks a PDF signature.")
            with fitz.open(stream=raw, filetype="pdf") as pdf:
                if pdf.needs_pass or len(pdf) > 300:
                    raise InvalidDocument("Use an unlocked PDF of at most 300 pages.")
                for n, page in enumerate(pdf, 1):
                    add(f"Page {n}", page.get_text(), n)
        elif ext == ".docx":
            with zipfile.ZipFile(BytesIO(raw)) as archive:
                entries = archive.infolist()
                if (
                    len(entries) > 2000
                    or sum(i.file_size for i in entries) > 32 * 1024**2
                ):
                    raise InvalidDocument("The expanded document is too large.")
                if not {"[Content_Types].xml", "word/document.xml"} <= set(
                    archive.namelist()
                ):
                    raise InvalidDocument("The file is not a Word document.")
            doc = WordDocument(BytesIO(raw))
            section = "Document body"
            for item in doc.iter_inner_content():
                if hasattr(item, "rows"):
                    for row in item.rows:
                        add(section, " | ".join(cell.text for cell in row.cells))
                else:
                    if item.style and item.style.name.startswith("Heading"):
                        section = normalized(item.text) or section
                    add(section, item.text)
        elif ext == ".txt":
            txt = raw.decode("utf-8-sig").replace("\r\n", "\n")
            if any(
                unicodedata.category(c) == "Cc" and c not in "\n\t\r" for c in txt
            ) or txt.lstrip().startswith(("%PDF-", "{\\rtf", "PK\x03")):
                raise InvalidDocument(
                    "The upload contains binary data. Choose a UTF-8 text file."
                )
            for n, block in enumerate(re.split(r"\n\s*\n", txt.strip()), 1):
                lines = block.strip().splitlines()
                heading = (
                    len(lines) > 1
                    and len(lines[0]) <= 100
                    and not lines[0].endswith((".", "!", "?"))
                )
                add(
                    lines[0] if heading else f"Section {n}",
                    "\n".join(lines[1:]) if heading else block,
                )
        else:
            raise InvalidDocument("Supported formats are PDF, DOCX and TXT.")
    except InvalidDocument:
        raise
    except Exception as exc:
        raise InvalidDocument(
            "The document could not be read. Check the format and try again."
        ) from exc
    if not parts:
        raise InvalidDocument("No readable text found. Scanned PDFs need a text layer.")
    return parts
