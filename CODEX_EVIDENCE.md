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

## Code and dependency review

Reviewed the numeric comparison rules and found that case folding could confuse MW and mW. Preserved case during exact comparison, added decimal-format and reporting-day tests, and ensured a body claim still receives a result when its wording also appears in a section label. Export notes now include claim-level results and original excerpts.

Checked installed versions against npm and PyPI advisories. Updated the multipart parser, FastAPI, Starlette and pytest, and replaced Next.js's nested PostCSS version with 8.5.34. The subsequent npm production audit reported zero vulnerabilities. PyPI reported no active advisories for the replacement Python versions at the time of the check.

## Backend acceptance

Ran `docker compose --profile test run --build --rm tests` with the updated dependencies. All 37 tests passed in 4.17 seconds. Starlette emitted one deprecation warning for its HTTPX test-client adapter. Windows Application Control blocked a native PyMuPDF module on the final host-native rerun, so the final Python acceptance run used the Linux deployment runtime.
