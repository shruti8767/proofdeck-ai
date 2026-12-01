"""Shared sentence boundaries for ingestion, generation and evidence lookup."""

import re

QUALIFIER = re.compile(
    r"\b(?:except(?:ion|ions)?|excluding|unless|provided(?: that)?|subject to|"
    r"conditional on|only (?:if|when|in|for|where)|not (?:in|for|when|until)|if|when|but|however|although|restricted to|"
    r"with the exception of|except for|in contrast|this excludes|this is subject to|"
    r"this applies only|this does not apply|the exception|the sole exception)\b",
    re.I,
)
NEGATION = re.compile(r"\b(?:not|never|no)\s+", re.I)
ABBREVIATION = re.compile(
    r"(?:\b(?:e\.g|i\.e|Dr|Mr|Ms|Mrs|Fig|No)|(?:\b[A-Z]\.)+[A-Z])\.$", re.I
)


def sentences(text):
    # A line wrap is not a sentence boundary. Keep a following exception
    # with its assertion, including when the source punctuates it separately.
    parts = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    result = []
    for part in filter(None, parts):
        if result and (QUALIFIER.match(part) or ABBREVIATION.search(result[-1])):
            result[-1] += " " + part
        else:
            result.append(part)
    return result


def source_sentences(segments):
    """Join carry-over text from old word-packed segments; retain its starting ID."""
    pending = None
    previous = None
    for seg in segments:
        parts = sentences(seg.text)
        if not parts:
            continue
        anchor = seg
        if pending:
            start, tail = pending
            same_section = getattr(previous, "section", "") == getattr(
                seg, "section", ""
            )
            first_word = parts[0].split()[0]
            old_wrap = same_section and len(previous.text) + 1 + len(first_word) > 1600
            next_page = (
                getattr(seg, "page", None)
                and getattr(previous, "page", None) != seg.page
            )
            continuation = (same_section or next_page) and QUALIFIER.match(parts[0])
            paragraph_wrap = same_section and first_word[0].islower()
            if continuation or (
                not tail.endswith((".", "!", "?"))
                and (old_wrap or next_page or paragraph_wrap)
            ):
                parts[0] = tail + " " + parts[0]
                anchor = start
            else:
                yield start, tail
        for part in parts[:-1]:
            yield anchor, part
            anchor = seg
        pending = (anchor, parts[-1])
        previous = seg
    if pending:
        yield pending
