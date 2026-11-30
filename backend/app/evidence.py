"""Conservative sentence-level evidence lookup. Similarity retrieves candidates only."""
import re
from collections import defaultdict
from dataclasses import dataclass

NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
STOP = set("a an the of to in on at for and is was by with as that from".split())


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def canonical(text):
    return " ".join(text.casefold().split()).rstrip(".!?")


def words(text):
    return set(re.findall(r"[\w%]+", canonical(text))) - STOP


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
                self.frames[(NUM.sub("#", key), tuple(YEAR.findall(key)))].append(i)
                for term in terms:
                    self.tokens[term].add(i)

    def result(self, i, status, why):
        sid, quote, _ = self.entries[i]
        return Finding(status, why, sid, quote)

    def check(self, claim):
        key = canonical(claim)
        matches = self.exact.get(key, [])
        frame = self.frames.get((NUM.sub("#", key), tuple(YEAR.findall(key))), [])
        conflicts = [i for i in frame if canonical(self.entries[i][1]) != key]
        if conflicts and NUM.search(key):
            if matches:
                return self.result(conflicts[0], "Needs Review", "Two passages report different values in the same wording and period.")
            return self.result(conflicts[0], "Conflicting", "The source uses the same subject, units and reporting period but gives a different numerical value.")
        if matches:
            return self.result(matches[0], "Supported", "The complete claim matches a source sentence, including its qualifiers and any figures.")
        terms = words(claim)
        candidates = set().union(*(self.tokens.get(t, set()) for t in terms))
        if candidates:
            def similarity(i):
                other = self.entries[i][2]
                return len(other & terms) / max(1, len(other | terms))
            best = max(sorted(candidates), key=similarity)
            if similarity(best) >= .32:
                quote = self.entries[best][1]
                clauses = re.split(r";\s*|\s+and\s+", claim, flags=re.I)
                if len(clauses) > 1 and any(canonical(c) == canonical(quote) for c in clauses):
                    return self.result(best, "Partially Supported", "One clause matches the passage. The remaining statement needs separate evidence.")
                return self.result(best, "Needs Review", "Related wording was found. Compare the subject, scope, dates, units and direction against the passage.")
        return Finding("Unsupported", "No source passage provides sufficient evidence for this statement.")


def chart_claims(chart, subtitle):
    for label, value in zip(chart["labels"], chart["values"]):
        if chart["unit"] == "%" and subtitle.startswith("Share of total electricity in "):
            period = subtitle.removeprefix("Share of total electricity in ")
            yield f"{label} supplied {value:g}% of total electricity in {period}."
        else:
            yield f"{label}: {value:g} {chart['unit']} ({subtitle or 'chart'})."


def slide_claims(data, structural):
    candidates = [data["title"], data.get("subtitle", ""), *data["content"]]
    chart = data.get("chart")
    if chart:
        candidates.extend(chart_claims(chart, data.get("subtitle", "")))
    return list(dict.fromkeys(s for line in candidates for s in sentences(line)
                              if s and s not in structural))
