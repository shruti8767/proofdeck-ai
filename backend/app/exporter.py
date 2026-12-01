"""Export structured slides to editable, self-contained Office Open XML."""

import math
import re
import textwrap
from dataclasses import dataclass
from io import BytesIO

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

from .numbers import chart_decimal


@dataclass(frozen=True)
class Palette:
    background: str
    foreground: str
    muted: str
    accent: str
    divider: str
    cover: str
    cover_text: str


PALETTES = {
    "professional": Palette(
        "FAFAFD", "192237", "536276", "6348CE", "DCDCEA", "23234A", "FFFFFF"
    ),
    "modern dark": Palette(
        "151C2D", "F4F5FC", "B8C2D7", "A899FF", "43506D", "201A3B", "FAF8FF"
    ),
    "minimal light": Palette(
        "FFFFFF", "202B30", "536266", "21685C", "DAE4DF", "E5F2EB", "19382F"
    ),
}
PAGE_WIDTH, PAGE_HEIGHT = 13 + 1 / 3, 7.5
LEFT, WIDTH = 0.78, PAGE_WIDTH - 1.56


def _color(value):
    return RGBColor.from_string(value)


def _clean(value):
    # Uploaded text and JSON edits may contain characters XML 1.0 cannot store.
    return re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", " ", str(value or "")
    )


def _paint(fill, value):
    fill.solid()
    fill.fore_color.rgb = _color(value)


def _style(paragraph, size, color, bold=False):
    paragraph.font.name = "Aptos"
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = _color(color)


def _frame(shape, text, size, color, bold=False):
    frame = shape.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    frame.margin_top = frame.margin_bottom = frame.margin_left = frame.margin_right = 0
    frame.text = _clean(text)
    for para in frame.paragraphs:
        _style(para, size, color, bold)
    return frame


def _box(slide, name, text, x, y, w, h, size, color, bold=False):
    shape = slide.shapes.add_textbox(*map(Inches, (x, y, w, h)))
    shape.name = name
    return _frame(shape, text, size, color, bold)


def _rule(slide, y, color, width=WIDTH, height=0.014):
    rule = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, *map(Inches, (LEFT, y, width, height))
    )
    _paint(rule.fill, color)
    rule.line.fill.background()


def _pages(items, column_chars, budget):
    """Break unusually dense edits into continuation slides, preserving every word."""
    pages = [[]]
    used = 0
    for index, text in enumerate(items, 1):
        lines = textwrap.wrap(_clean(text), width=column_chars)
        for offset in range(0, len(lines), budget - 1):
            chunk = lines[offset : offset + budget - 1]
            cost = len(chunk) + 1
            if pages[-1] and used + cost > budget:
                pages.append([])
                used = 0
            # Keep the exact input when it fits, including punctuation and newlines.
            content = _clean(text) if len(chunk) == len(lines) else " ".join(chunk)
            pages[-1].append((index, content))
            used += cost
    return pages


def _list(slide, items, layout, p, x, y, w, h):
    frame = _box(slide, "Content", "", x, y, w, h, 21, p.foreground)
    for idx, (ordinal, content) in enumerate(items):
        para = frame.paragraphs[0] if idx == 0 else frame.add_paragraph()
        para.text = content
        _style(para, 21, p.foreground)
        para.space_after = Pt(12)
        para.line_spacing = 1.13
        if layout in {
            "agenda",
            "process",
            "references",
            "bullet points",
            "bullets",
            "bullet",
        }:
            props = para._p.get_or_add_pPr()
            props.set("marL", str(Inches(0.44)))
            props.set("indent", str(-Inches(0.39)))
            if layout in {"agenda", "process", "references"}:
                marker = OxmlElement("a:buAutoNum")
                marker.set("type", "arabicPeriod")
                marker.set("startAt", str(ordinal))
            else:
                marker = OxmlElement("a:buChar")
                marker.set("char", "•")
            props.insert_element_before(marker, "a:tabLst", "a:defRPr")


def _comparison(slide, items, p):
    table = slide.shapes.add_table(
        len(items), 2, *map(Inches, (LEFT, 2.45, WIDTH, min(3.9, len(items) * 0.87)))
    ).table
    table.columns[0].width = Inches(1)
    table.columns[1].width = Inches(WIDTH - 1)
    for row, (number, text) in enumerate(items):
        for col, value in enumerate((str(number).zfill(2), text)):
            cell = table.cell(row, col)
            _paint(cell.fill, p.cover if col == 0 else p.background)
            cell.margin_left = Inches(0.13)
            cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.07)
            cell.text = value
            cell.text_frame.word_wrap = True
            cell.text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
            for para in cell.text_frame.paragraphs:
                _style(para, 18, p.cover_text if col == 0 else p.foreground, col == 0)


def _literal_label(value):
    # XlsxWriter interprets formulas and links in strings by default. Keep text
    # from an uploaded report inert inside the embedded chart workbook.
    value = _clean(value)
    if re.match(
        r"\s*(?:[=+@-]|\{=|(?:https?|ftp|mailto|internal|external):)", value, re.I
    ):
        return "'" + value
    return value


def _chart(slide, chart, p, x, width):
    labels, values = chart["labels"], chart["values"]
    if (
        not labels
        or len(labels) != len(values)
        or not all(math.isfinite(float(v)) for v in values)
    ):
        raise ValueError("A chart needs matching labels and finite numerical values.")
    data = CategoryChartData()
    data.categories = [_literal_label(label) for label in labels]
    data.add_series(
        _literal_label(chart.get("unit") or "Value"),
        [float(chart_decimal(v)) for v in values],
    )
    graphic = slide.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED, *map(Inches, (x, 2.45, width, 3.95)), data
    ).chart
    # Chart-area fill is only exposed through DrawingML in python-pptx.
    properties = OxmlElement("c:spPr")
    properties.append(OxmlElement("a:noFill"))
    graphic._chartSpace.insert_element_before(
        properties, "c:txPr", "c:externalData", "c:printSettings", "c:extLst"
    )
    graphic.has_title = bool(chart.get("unit"))
    if graphic.has_title:
        title = graphic.chart_title.text_frame
        title.text = _clean(chart["unit"])
        _style(title.paragraphs[0], 15, p.muted)
    graphic.has_legend = False
    for axis in (graphic.category_axis, graphic.value_axis):
        axis.tick_labels.font.size = Pt(12)
        axis.tick_labels.font.color.rgb = _color(p.muted)
    graphic.value_axis.has_major_gridlines = False
    _paint(graphic.series[0].format.fill, p.accent)
    labels_style = graphic.plots[0]
    labels_style.has_data_labels = True
    labels_style.data_labels.font.size = Pt(12)
    labels_style.data_labels.font.color.rgb = _color(p.foreground)


def _footer(slide, model, number, ink, line):
    refs = list(
        dict.fromkeys(_clean(ref) for ref in model.get("source_references", []) if ref)
    )
    footer = "ProofDeck AI"
    if refs:
        evidence = " · ".join(refs)
        footer = (
            f"Source · {evidence}"
            if len(evidence) < 110
            else "Source references in speaker notes"
        )
    _rule(slide, 6.75, line)
    _box(slide, "Source reference", footer, LEFT, 6.89, WIDTH - 0.8, 0.32, 11, ink)
    index = _box(
        slide, "Slide number", str(number), PAGE_WIDTH - 1.42, 6.89, 0.64, 0.32, 11, ink
    )
    index.paragraphs[0].alignment = PP_ALIGN.RIGHT
    notes = [_clean(model.get("notes"))]
    if refs:
        notes.append("Sources\n" + "\n".join(refs))
    slide.notes_slide.notes_text_frame.text = "\n\n".join(filter(None, notes))


def export_pptx(deck: dict) -> bytes:
    """Render to memory and independently reopen the package before delivery."""
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(PAGE_WIDTH), Inches(PAGE_HEIGHT)
    prs.core_properties.title = _clean(
        deck.get("title", deck.get("presentation_title", "Presentation"))
    )[:255]
    prs.core_properties.author = "ProofDeck AI"
    theme = (
        _clean(deck.get("theme", "professional"))
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )
    p = PALETTES[theme]
    for model in deck["slides"]:
        layout = (
            _clean(model.get("layout", "bullets"))
            .lower()
            .replace("_", " ")
            .replace("-", " ")
        )
        chart = model.get("chart")
        items = model.get("content", [])
        pages = _pages(items, 38 if chart else 78, 11 if chart else 15)
        for part, entries in enumerate(pages):
            slide = prs.slides.add_slide(prs.slide_layouts[5])
            cover = (
                layout in {"title", "section", "divider", "section divider"}
                and not entries
                and not chart
            )
            ink = p.cover_text if cover else p.foreground
            _paint(slide.background.fill, p.cover if cover else p.background)
            _rule(slide, 0.65, p.accent, 0.76, 0.065)
            title = slide.shapes.title
            title.left, title.top = Inches(LEFT), Inches(1.58 if cover else 0.86)
            title.width, title.height = Inches(WIDTH), Inches(2.38 if cover else 1.05)
            heading = _clean(model["title"]) + (" (continued)" if part else "")
            _frame(title, heading, 52 if cover else 34, ink, bold=True)
            if model.get("subtitle"):
                _box(
                    slide,
                    "Subtitle",
                    model["subtitle"],
                    LEFT,
                    4.12 if cover else 1.96,
                    WIDTH,
                    1.36 if cover else 0.43,
                    24 if cover else 17,
                    ink if cover else p.muted,
                )
            if entries and layout == "comparison" and not chart:
                _comparison(slide, entries, p)
            elif entries:
                _list(slide, entries, layout, p, LEFT, 2.5, 5 if chart else WIDTH, 3.93)
            if chart and not part:
                _chart(
                    slide,
                    chart,
                    p,
                    LEFT + 5.45 if entries else LEFT,
                    WIDTH - 5.45 if entries else WIDTH,
                )
            _footer(
                slide,
                model,
                len(prs.slides),
                ink if cover else p.muted,
                p.accent if cover else p.divider,
            )
    if not len(prs.slides):
        raise ValueError("A presentation requires at least one slide.")
    output = BytesIO()
    prs.save(output)
    output.seek(0)
    reopened = Presentation(output)
    if len(reopened.slides) != len(prs.slides) or any(
        slide.shapes.title is None for slide in reopened.slides
    ):
        raise ValueError("The generated PowerPoint could not be validated.")
    return output.getvalue()
