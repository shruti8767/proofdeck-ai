from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pytest
from pptx import Presentation

from backend.app.evidence import EvidenceIndex, chart_claims
from backend.app.exporter import export_pptx
from backend.app.generation import DemoProvider
from backend.app.numbers import chart_decimal
from backend.app.processing import chunks
from backend.app.schemas import Chart

FACT = "Production reached 46 GWh in 2025."


def segment(section, text, key="source"):
    return SimpleNamespace(id=key, section=section, text=text, page=None)


@pytest.mark.parametrize(
    "north,south",
    [
        ("North region", "South region"),
        ("India", "Canada"),
        ("California", "Texas"),
        ("State of Kerala", "State of Gujarat"),
        ("Province of Ontario", "Province of Alberta"),
        ("Atlas division", "Orion division"),
        ("Ontario", "Alberta"),
        ("Lyon", "Bordeaux"),
    ],
)
def test_context_is_checked_before_support_or_numeric_conflict(north, south):
    index = EvidenceIndex(
        [segment(north, FACT), segment(south, FACT.replace("46", "58"), "other")]
    )
    supported = index.check(FACT, north)
    assert (supported.status, supported.segment_id, supported.excerpt) == (
        "Supported",
        "source",
        FACT,
    )
    conflict = index.check(FACT, south)
    assert (conflict.status, conflict.segment_id) == ("Conflicting", "other")
    assert (
        EvidenceIndex([segment(north, FACT)]).check(FACT, south).status
        == "Needs Review"
    )
    assert EvidenceIndex([segment(north, FACT)]).check(FACT).status == "Needs Review"


def test_explicit_region_in_claim_matches_section_only_when_consistent():
    index = EvidenceIndex([segment("North region", FACT)])
    assert index.check(FACT[:-1] + " in the North region.").status == "Supported"
    assert index.check(FACT[:-1] + " in the South region.").status == "Needs Review"
    assert index.check(FACT, "Results for the South region").status == "Needs Review"


def test_mentions_of_two_places_do_not_override_the_source_heading():
    sentence = "Production in North and South reached 46 GWh in 2025."
    index = EvidenceIndex([segment("North region", sentence)])
    assert index.check(sentence, "South region").status == "Needs Review"
    assert index.check(sentence, "North region").status == "Supported"


@pytest.mark.parametrize(
    "qualified",
    [
        "The target was met except in the southern region.",
        "The target was met only if backup capacity was available.",
        "The target was not met.",
        "The target was met. However, the southern district was excluded.",
        "If backup capacity was available, the target was met.",
        "The target was met. This does not apply to the South region.",
        "The target was met. Only in the North region.",
    ],
)
def test_qualifier_omission_returns_the_full_passage(qualified):
    index = EvidenceIndex([segment("Operations", qualified)])
    verdict = index.check("The target was met.")
    assert verdict.status in ("Needs Review", "Partially Supported")
    assert (verdict.segment_id, verdict.excerpt) == ("source", qualified)


def test_old_and_new_segments_keep_boundary_exception():
    lead = "The target was met"
    sentence = lead + " except in the southern region."
    # Pick a prefix that puts the end of 'met' exactly at the old 1600 character cutoff.
    prefix = ("x" * (1600 - len(lead) - 2)) + ". "
    packed = list(chunks(prefix + sentence))
    assert packed == [prefix.strip(), sentence]
    legacy = [
        segment("Operations", prefix + lead, "first"),
        segment("Operations", "except in the southern region.", "next"),
    ]
    finding = EvidenceIndex(legacy).check(lead + ".")
    assert finding.status == "Needs Review"
    assert (finding.segment_id, finding.excerpt) == ("first", sentence)
    item = SimpleNamespace(title="Operations", layout="bullets", segment_ids=["first"])
    slide = DemoProvider().generate_slides(None, legacy, [item])[0]
    assert slide.content == [sentence]
    long_sentence = "Storage " * 260 + "was available only when installed."
    assert list(chunks(long_sentence)) == [long_sentence]


def test_unqualified_duplicate_does_not_hide_an_applicable_exception():
    draft = "The target was met."
    qualified = "The target was met except in the southern region."
    index = EvidenceIndex(
        [segment("Operations", draft), segment("Operations", qualified, "detail")]
    )
    finding = index.check(draft)
    assert (finding.status, finding.segment_id, finding.excerpt) == (
        "Needs Review",
        "detail",
        qualified,
    )


def test_chart_value_is_identical_in_claim_xml_and_embedded_workbook():
    values = [46.00004, 0.1 + 0.2, 12.345678901234567, -0.0]
    canonical = [
        Decimal("46.00004"),
        Decimal("0.3"),
        Decimal("12.3456789012346"),
        Decimal("0"),
    ]
    chart = Chart(
        labels=["Wind", "Solar", "Gas", "Hydro"], values=values, unit="%"
    ).model_dump()
    assert [chart_decimal(v) for v in chart["values"]] == canonical
    subtitle = "Share of total electricity in 2025"
    claims = list(chart_claims(chart, subtitle))
    assert claims[0] == "Wind supplied 46.00004% of total electricity in 2025."
    evidence = segment(
        "Generation mix", "Wind supplied 46% of total electricity in 2025."
    )
    assert EvidenceIndex([evidence]).check(claims[0]).status == "Conflicting"
    assert [Decimal(c.split("supplied ")[1].split("%")[0]) for c in claims] == canonical
    # Exercise export of legacy JSON values too, without running schema validation first.
    deck = {
        "title": "Review",
        "slides": [
            {
                "title": "Review",
                "layout": "chart",
                "chart": {**chart, "values": values},
                "subtitle": subtitle,
            }
        ],
    }
    payload = export_pptx(deck)
    ppt = Presentation(BytesIO(payload))
    native = next(shape.chart for shape in ppt.slides[0].shapes if shape.has_chart)
    assert [Decimal(str(v)) for v in native.series[0].values] == canonical
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with ZipFile(BytesIO(payload)) as archive:
        with ZipFile(
            BytesIO(
                archive.read(next(n for n in archive.namelist() if n.endswith(".xlsx")))
            )
        ) as book:
            sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            points = [
                Decimal(cell.findtext("s:v", namespaces=ns))
                for cell in sheet.findall(".//s:c", ns)
                if cell.get("r", "").startswith("B") and cell.get("r") != "B1"
            ]
    assert points == canonical
