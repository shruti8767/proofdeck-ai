from types import SimpleNamespace

import pytest

from backend.app.evidence import EvidenceIndex


source = "Wind supplied 46% of total electricity in 2025."
index = EvidenceIndex([SimpleNamespace(id="real-segment", text=source)])


@pytest.mark.parametrize("claim,status", [
    (source, "Supported"),
    (source.replace("46%", "48%"), "Conflicting"),
    (source.replace("2025", "2024"), "Needs Review"),
    (source.replace("46%", "46 MW"), "Needs Review"),
    (source.replace("supplied", "did not supply"), "Needs Review"),
    ("Wind supplied 46% of total electricity in 2025 and prices fell.", "Partially Supported"),
    ("All warehouses are automated.", "Unsupported"),
])
def test_claim(claim, status):
    result = index.check(claim)
    assert result.status == status
    assert result.segment_id == (None if status == "Unsupported" else "real-segment")


def test_empty_source():
    assert EvidenceIndex([]).check(source).segment_id is None


def test_disagreeing_sources():
    other = SimpleNamespace(id="b", text=source.replace("46%", "49%"))
    assert EvidenceIndex([SimpleNamespace(id="a", text=source), other]).check(source).status == "Needs Review"
