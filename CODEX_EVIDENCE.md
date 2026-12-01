# Codex build evidence

## Critical bug sprint acceptance · 1 December 2026

| Check | Command or inspection | Final result |
|---|---|---|
| All Python tests | `docker compose -p proofdeck-sprint-qa --profile test run --build --rm --no-deps tests python -m pytest backend/tests -q --tb=short` | 58 passed in 5.62 s, one Starlette HTTPX test-client deprecation warning. |
| Frontend static checks | From `frontend/`, `npm.cmd run lint` and `npm.cmd run typecheck` | Both exited 0. |
| Production compilation | From `frontend/`, `npm.cmd run build` | Next.js 15.5.29 compiled and generated all eight static pages. |
| Browser workflows | From `frontend/`, `npm.cmd run e2e` with `PLAYWRIGHT_CHANNEL=chrome` and `PLAYWRIGHT_BASE_URL=http://127.0.0.1:3185` | 5 passed in 12.8 s on the production frontend with a disposable PostgreSQL 16 backend. |
| Database migration | `python -m alembic upgrade 0001`, `python -m alembic upgrade head`, `python -m alembic current`, `python -m alembic check` | Both SQLite and PostgreSQL reached `0002 (head)` and reported `No new upgrade operations detected.` |

The verifier regressions in `backend/tests/test_verification_regressions.py` exercise identical wording across regions, unestablished scope, exceptions and negations, legacy chunk reconstruction, and conflicting numerical values. The chart test compared the claim decimals with both the reopened PowerPoint native series and worksheet cells in its embedded workbook. The four values were `46.00004`, `0.3`, `12.3456789012346`, and `0`. The API regression in `backend/tests/test_workflow.py` also inspected the speaker notes after refreshing previously stored verdicts.

In Chrome, `frontend/tests/verification.spec.ts` uploaded the regional source, changed the slide attribution and checked the original citation and full exception under **Needs Review**. The two tests in `frontend/tests/unsaved.spec.ts` exercised Documents, Dashboard, browser Back, validation failure, explicit discard, save and reload. The original sample/export and mobile-upload workflows passed in the same run. QA used isolated local services and synthetic documents.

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

## UI implementation and debugging

Built the Next.js public landing page, sample library, workspace dashboard, uploader, outline configuration, slide editor and claim verification view. Inspected the landing page at 1340 × 900 and the editor at 390 × 844. The desktop sample workflow passed on the first browser run. The mobile test found a 902 px document width on a 390 px viewport. Correcting the fieldset and filmstrip minimum widths reduced the measured width to 390 px. A production build also identified a nonexistent Geist stylesheet import; the app now bundles the installed package's index stylesheet.

## Browser and build verification

Ran `npm run lint`, `npm run typecheck` and `npm run build`. All passed with Next.js 15.5.29. Ran Playwright with installed Chrome against the Compose frontend. Both end-to-end tests passed in 7.1 seconds. The desktop case demonstrated a saved 99% claim against the original 46% passage, downloaded a PPTX and reopened the deck from the dashboard. The mobile case uploaded a private TXT file and generated a presentation at 390 px.

## Local deployment and release rehearsal

Started Docker Desktop and built the three-service Linux Compose application. PostgreSQL and FastAPI reported healthy, the homepage returned HTTP 200 and the API health response was ok. Port 3000 was occupied, so the ignored local .env sets WEB_PORT=3174. A separate run through the HTTP API produced the committed example deck with 12 slides, one native chart and 21 supported claim results. Inspected its ZIP parts and the live OpenAPI schema.

## Documentation and final review

Added the contributor guide, implementation plan, architecture, API reference, testing instructions, deployment guide, changelog and runnable GitHub Actions checks. Reviewed the release files and environment exclusions, checked migration startup against PostgreSQL, and retained the sample output alongside its fictional source in the repository. No paid OpenAI calls or public cloud deployments were made. Provider failure paths were exercised with simulated responses. GitHub Actions and Render configuration await an owner-provisioned public repository and host.
