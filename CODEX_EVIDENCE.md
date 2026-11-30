# Codex build evidence

## Inspection and planning
The workspace started empty without Git history. Codex inspected the attached specification, initialized main and committed the plan and contributor guide in 8cc3b5b.

## Implementation
Created the relational baseline, bounded document extraction, native PowerPoint themes, sample documents, deterministic generation, optional OpenAI adapter and session-scoped API. The local Python environment uses CPython 3.12.16.

## Test design
Fixtures synthesize real PDF and DOCX documents. The evidence tests mutate values, units, dates and negation. HTTP tests use isolated SQLite databases and reopen returned PowerPoints.

## Debugging
A missing Microsoft C++ runtime prevented PyMuPDF from loading on this Windows host. Supplied msvcp140.dll to the ignored local virtual environment using the installed desktop runtime. Shortened parametrized pytest IDs after Windows rejected an oversized environment entry generated from an 8 MB test fixture.

## Backend milestone
Ran `python -m pytest backend/tests -q --tb=short`. Result: 30 passed, one Starlette test-client deprecation warning.
