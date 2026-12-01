from types import SimpleNamespace

import pytest

from backend.app.evidence import EvidenceIndex, slide_claims


source = "Wind supplied 46% of total electricity in 2025."
index = EvidenceIndex([SimpleNamespace(id="real-segment", text=source)])


@pytest.mark.parametrize(
    "claim,status",
    [
        (source, "Supported"),
        (source.replace("46%", "46.0%"), "Supported"),
        (source.replace("46%", "48%"), "Conflicting"),
        (source.replace("2025", "2024"), "Needs Review"),
        (source.replace("46%", "46 MW"), "Needs Review"),
        (source.replace("supplied", "did not supply"), "Needs Review"),
        (
            "Wind supplied 46% of total electricity in 2025 and prices fell.",
            "Partially Supported",
        ),
        ("All warehouses are automated.", "Unsupported"),
    ],
)
def test_claim(claim, status):
    result = index.check(claim)
    assert result.status == status
    assert result.segment_id == (None if status == "Unsupported" else "real-segment")


def test_empty_source():
    assert EvidenceIndex([]).check(source).segment_id is None


def test_body_claim_still_checked_when_it_repeats_a_section_label():
    data = {"title": "Overview", "layout": "bullets", "content": [source]}
    assert slide_claims(data, {"Overview", source}) == [source]


def test_different_day_is_not_a_conflict():
    day = SimpleNamespace(id="d", text="Solar supplied 40 MW on June 12 in 2025.")
    assert (
        EvidenceIndex([day]).check(day.text.replace("June 12", "June 13")).status
        == "Needs Review"
    )


def test_si_unit_case_and_decimal_comma():
    segment = SimpleNamespace(id="s", text="Output reached 46 MW in 2025.")
    source_index = EvidenceIndex([segment])
    assert source_index.check("Output reached 46 mW in 2025.").status == "Needs Review"
    assert source_index.check("Output reached 4,6 MW in 2025.").status != "Supported"


def test_disagreeing_sources():
    other = SimpleNamespace(id="b", text=source.replace("46%", "49%"))
    assert (
        EvidenceIndex([SimpleNamespace(id="a", text=source), other])
        .check(source)
        .status
        == "Needs Review"
    )
