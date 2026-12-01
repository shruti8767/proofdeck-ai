"""Conservative sentence-level evidence lookup. Similarity retrieves candidates only."""

import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

NUM = re.compile(r"(?<![\w.])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DATES = re.compile(
    rf"\b(?:\d{{4}}[-/]\d{{1,2}}[-/]\d{{1,2}}|\d{{1,2}}[-/]\d{{1,2}}[-/]\d{{2,4}}|{MONTH}\s+\d{{1,2}}\b|\d{{1,2}}\s+{MONTH}\b|(?:quarter|week|day|year)\s+\d+|q[1-4])",
    re.I,
)
STOP = set("a an the of to in on at for and is was by with as that from".split())


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def canonical(text):
    # Case carries meaning for SI units such as MW and mW.
    return " ".join(text.split()).rstrip(".")


def words(text):
    return set(re.findall(r"[\w%]+", canonical(text).casefold())) - STOP


def frame_key(text):
    return NUM.sub("#", text), tuple(YEAR.findall(text)), tuple(DATES.findall(text))


def quantities(text):
    return tuple(Decimal(m.replace(",", "")) for m in NUM.findall(text))


@dataclass(frozen=True)
class Finding:
    status: str
    explanation: str
    segment_id: str | None = None
    excerpt: str = ""
    method: str = "Deterministic passage comparison"


class EvidenceIndex:
    def __init__(self, segments):
        self.entries = []
        self.exact = defaultdict(list)
        self.tokens = defaultdict(set)
        self.frames = defaultdict(list)
        for seg in segments:
            for quote in sentences(seg.text):
                key = canonical(quote)
                i = len(self.entries)
                terms = words(quote)
                self.entries.append((seg.id, quote, terms))
                self.exact[key].append(i)
                self.frames[frame_key(key)].append(i)
                for term in terms:
                    self.tokens[term].add(i)

    def result(self, i, status, why):
        sid, quote, _ = self.entries[i]
        return Finding(status, why, sid, quote)

    def check(self, claim):
        key = canonical(claim)
        matches = self.exact.get(key, [])
        frame = self.frames.get(frame_key(key), [])
        numbers = quantities(key)
        equivalent = [
            i
            for i in frame
            if numbers and quantities(canonical(self.entries[i][1])) == numbers
        ]
        conflicts = [i for i in frame if numbers and i not in equivalent]
        if conflicts and NUM.search(key):
            if matches or equivalent:
                return self.result(
                    conflicts[0],
                    "Needs Review",
                    "Two passages report different values in the same wording and period.",
                )
            other = quantities(canonical(self.entries[conflicts[0]][1]))
            if sum(a != b for a, b in zip(numbers, other)) == 1:
                return self.result(
                    conflicts[0],
                    "Conflicting",
                    "The source uses the same subject, units and reporting period but gives a different numerical value.",
                )
            return self.result(
                conflicts[0],
                "Needs Review",
                "Several quantities differ. Check the scope and figures against the original passage.",
            )
        if matches:
            return self.result(
                matches[0],
                "Supported",
                "The complete claim matches a source sentence, including its qualifiers and any figures.",
            )
        if equivalent:
            return self.result(
                equivalent[0],
                "Supported",
                "Wording, units, period and numerical values match after normalizing number formatting.",
            )
        terms = words(claim)
        candidates = set().union(*(self.tokens.get(t, set()) for t in terms))
        if candidates:

            def similarity(i):
                other = self.entries[i][2]
                return len(other & terms) / max(1, len(other | terms))

            best = max(sorted(candidates), key=similarity)
            if similarity(best) >= 0.32:
                quote = self.entries[best][1]
                clauses = re.split(r";\s*|\s+and\s+", claim, flags=re.I)
                if len(clauses) > 1 and any(
                    canonical(c) == canonical(quote) for c in clauses
                ):
                    return self.result(
                        best,
                        "Partially Supported",
                        "One clause matches the passage. The remaining statement needs separate evidence.",
                    )
                return self.result(
                    best,
                    "Needs Review",
                    "Related wording was found. Compare the subject, scope, dates, units and direction against the passage.",
                )
        return Finding(
            "Unsupported",
            "No source passage provides sufficient evidence for this statement.",
        )


def chart_claims(chart, subtitle):
    for label, value in zip(chart["labels"], chart["values"]):
        if chart["unit"] == "%" and subtitle.startswith(
            "Share of total electricity in "
        ):
            period = subtitle.removeprefix("Share of total electricity in ")
            yield f"{label} supplied {value:g}% of total electricity in {period}."
        else:
            yield f"{label}: {value:g} {chart['unit']} ({subtitle or 'chart'})."


def slide_claims(data, structural):
    candidates = [
        s for s in (data["title"], data.get("subtitle", "")) if s not in structural
    ]
    for line in data["content"]:
        if data["layout"] in ("agenda", "references") and line in structural:
            continue
        candidates.append(line)
    chart = data.get("chart")
    if chart:
        candidates.extend(chart_claims(chart, data.get("subtitle", "")))
    return list(dict.fromkeys(s for line in candidates for s in sentences(line)))
