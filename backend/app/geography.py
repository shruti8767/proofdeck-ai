"""Recognize English geographic names and explicitly labeled organizational scopes."""

import re
from pathlib import Path

PLACES = [
    line
    for line in Path(__file__)
    .with_name("places.txt")
    .read_text(encoding="utf-8")
    .splitlines()
    if line and not line.startswith("#")
]
ALIASES = {
    "usa": "united states",
    "u.s.": "united states",
    "u.s.a.": "united states",
    "united states of america": "united states",
    "uk": "united kingdom",
    "u.k.": "united kingdom",
    "québec": "quebec",
    "northern": "north",
    "southern": "south",
    "eastern": "east",
    "western": "west",
}
DIRECTIONS = "north south east west northeast northwest southeast southwest".split()
REGION_TYPES = (
    r"region|state|province|district|county|territory|country|division|branch|office"
)
NAMES = re.compile(
    r"(?<!\w)(?:"
    + "|".join(
        re.escape(n)
        for n in sorted(set(PLACES + list(ALIASES) + DIRECTIONS), key=len, reverse=True)
    )
    + r")(?!\w)",
    re.I,
)
LOCATIVE = re.compile(
    r"\b(?:in|within|across)\s+(?:the\s+)?(?:"
    + NAMES.pattern
    + r")(?:[-\s]+(?:"
    + REGION_TYPES
    + r"))?(?!\w),?\s*",
    re.I,
)
PROPER = r"[A-Z][\w’'-]*(?:[ \t]+[A-Z][\w’'-]*){0,3}"
NAMED = re.compile(
    rf"\b(?:(?i:in|across|within|(?:{REGION_TYPES}) of)\s+({PROPER})|({PROPER})\s+(?i:{REGION_TYPES})\b)"
)
TYPED = re.compile(
    rf"\b(?i:{REGION_TYPES})\s*[:=]\s*([\w'-]+(?:[ \t]+[A-Z][\w'-]*){{0,2}})"
)


def locations(text):
    found = {
        ALIASES.get(m.group().casefold(), m.group().casefold())
        for m in NAMES.finditer(text)
    }
    # Match the uppercase abbreviation, but leave the English pronoun alone.
    if re.search(r"\bUS\b", text):
        found.add("united states")
    for match in NAMED.finditer(text):
        name = match.group(1) or match.group(2)
        if not NAMES.fullmatch(name) and name != "US":
            # Keep the whole named entity even when it contains a known place
            # (e.g. New York City belongs to a different scope from New York).
            normalized = re.sub(rf"[- ]+(?:{REGION_TYPES})$", "", name, flags=re.I)
            if not NAMES.fullmatch(normalized):
                found.add(normalized.casefold())
    for match in TYPED.finditer(text):
        name = match.group(1).casefold()
        found.add(ALIASES.get(name, name))
    return frozenset(found)


def statement_without_place(text):
    """Allow an explicit place to match an equivalent section-scoped quote."""
    return " ".join(LOCATIVE.sub(" ", text).split())


def heading_locations(text):
    """Treat an otherwise unidentified proper-name heading as an opaque scope."""
    heading, _, rest = text.strip().partition("\n")
    scope = locations(heading) | locations(rest)
    if scope or not re.fullmatch(PROPER, heading):
        return scope
    if heading.casefold() in {
        "overview",
        "introduction",
        "summary",
        "results",
        "operations",
        "agenda",
        "key takeaways",
        "source references",
        "untitled slide",
        "document body",
    }:
        return scope
    # Matching the literal name is sufficient. Guessing which place an unknown
    # heading denotes would grant support when the source never names it.
    return frozenset([heading.casefold()])
