# Codex build evidence

## Eight competition lifecycle stages

| Stage | Genuine evidence |
|---|---|
| 1. Repository inspection | The original workspace inventory and build brief are recorded under **Inspection and planning** below. The final review started from a clean `f3f431b` and inspected both saved image scans, the Dockerfiles, proxy, database settings and Blueprint. |
| 2. Planning | Commit `8cc3b5b` established the implementation plan and contributor conventions before the feature commits. [Milestones](IMPLEMENTATION_PLAN.md) |
| 3. Implementation | Commit `2f393ee` added ingestion, persisted evidence and PowerPoint export; `411c739` delivered the editor and browser workflows. [Architecture](ARCHITECTURE.md) |
| 4. Test generation | `d0c8e9e` added regressions for geographic scope, missing qualifiers, precision and dirty navigation. `f3f431b` added the synchronized export race and malformed-provider cases. [Backend tests](backend/tests/) · [Browser tests](frontend/tests/) |
| 5. Debugging | The mobile layout overflow was measured and corrected. The export race was isolated by pausing between evidence and slide reads. In this release the backup image was narrowed after its first security scan, then the upload and restore were repeated. |
| 6. Code and security review | `934f04a` hardened evidence comparisons. The current review checked the stable package status and runtime context for all 13 Debian advisory IDs. [Package findings](ENGINEERING_REVIEW.md) |
| 7. Documentation | `5c90683` supplied the guides and runnable local evaluation. The final handoff adds costs, scoped database and S3 credentials, retention, recovery and an eight-step public judge walkthrough. [Operator guide](DEPLOYMENT.md) · [Judge guide](README.md) |
| 8. Final review and release rehearsal | `f3f431b` passed local release acceptance. The final candidate passed 73 backend tests and five browser workflows. Its browser download opened in PowerPoint, and a backup from the final runner restored successfully from the emulator. Public deployment, remote GitHub Actions, real S3 and independent judging at a public URL remain pending. |

## Final release rehearsal · 2 December 2026

- A fresh `docker compose --profile test build --pull --no-cache api web tests` used the stable runtimes. The backend suite passed **73 in 8.58 s** with one Starlette test-client deprecation warning. Frontend lint, route/type generation, TypeScript and production build succeeded. Chrome passed **5 in 13.9 s** through port 3187 of an isolated Compose project.
- The Playwright desktop case retained its actual download in the per-test output directory. ZIP CRC checks and python-pptx reopening passed. Microsoft PowerPoint 15.0 opened the same file read-only, showing eight slides and one native chart.
- Trivy 0.77.0 refreshed its database and scanned the local images. Final findings were **API 53 High / 0 Critical**, **web 50 / 0**, **backup 0 / 0**. No final High/Critical row listed a fixed version. The vendor status and limits of the reachability checks are in the engineering review.
- The final client-only job used PostgreSQL client 16.16 and database-scoped SELECT privileges. It uploaded a 33,110-byte synthetic archive to Moto and failed on a missing destination. Download checksum, archive catalog and a transactional restore passed. Matching source/recovery fingerprints covered 1 Alembic row, 6 users, 5 documents, 31 segments, 5 presentations, 40 slides, 60 claims, 60 verification results and 1 export job. The emulator shared the Docker host. This run provides no evidence of a real off-host backup or unattended cloud schedule.

## Competition release acceptance · 2 December 2026

| Check | Recorded result |
|---|---|
| Full backend suite | `docker compose --env-file .local/competition-qa.env -p proofdeck-judging-qa --profile test run --build --rm --no-deps tests python -m pytest backend/tests -q --tb=short` completed with **73 passed in 6.19 s**, one Starlette test-client deprecation warning. The environment file was private, synthetic QA configuration. From a fresh checkout use the normal Compose settings in the deployment guide. |
| Frontend | `npm.cmd run lint`, `npm.cmd run typecheck` and `npm.cmd run build` exited 0 under `frontend/`. The Next.js 15.5.29 standalone production image built successfully. |
| Browser | `npm.cmd run e2e` with `PLAYWRIGHT_CHANNEL=chrome` and `PLAYWRIGHT_BASE_URL=http://127.0.0.1:3186` passed **5 workflows in 18.4 s** against the final images and PostgreSQL 16. No provider key was configured. |
| Edit/export interleaving | `test_export_overlapping_edit` paused the exporter after reading evidence and committed an edit on a separate request. Both the SQLite suite and a separate PostgreSQL run returned 409, recorded no job for the rejected export and reopened the revision-2 PPTX with the edited title and matching claim in the notes. |
| Provider regression | Mocked malformed JSON, null/wrong container types, missing or empty choices, malformed messages/content, schema-invalid content and HTTP 429/503 all reached local fallback after two attempts. A valid completion retained the OpenAI engine label. |
| Samples, cookies and restore | A live proxy import compared Energy, Business and Technology original bytes with the packaged files. A synthetic private TXT and a 12-slide energy deck with 22 claim results were included in the backup. `pg_dump -Fc` and `pg_restore --single-transaction --exit-on-error --no-owner --no-acl` restored an empty recovery database. The original session read identical deck and evidence data and all four SHA-256 hashes matched. A previous export record survived, a new native-chart PPTX reopened, and another session could not read the deck. Alembic reported no drift. |
| Configuration | `docker compose config --quiet` passed, all three containers became healthy, and Alembic reported `0002 (head)`. Both final application UIDs were 10001. The Render Blueprint passed its official Draft 2020-12 JSON schema and service-reference checks. An extra local web container used only `API_BACKEND_HOSTPORT=api:8000` and `PORT=4011` and served a successful proxied health response. |
| Dependencies and images | npm audit returned 0. PyPI reported no active advisories for 32 installed Python distributions checked in the build. Trivy scanned both local release image archives with high and critical severity enabled. Final API image ID begins `a7253c8f9fb4`. Final web image ID begins `40c3e18df95c`. Both had 0 critical findings and the same 13 residual high-severity Debian IDs. The package-level counts and IDs are in the engineering review. |

All cloud-specific checks are pending owner provisioning. The local restore used a separate database in the same PostgreSQL instance. An off-host backup and a restore in the target hosting environment are still required for release sign-off. [Deployment checklist](DEPLOYMENT.md) · [Detailed review](ENGINEERING_REVIEW.md)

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
