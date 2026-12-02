# ProofDeck AI final engineering review

## Final public release readiness · 2 December 2026

**Functional acceptance passed locally. Public launch awaits owner approval.** Both application images still contain 13 distinct high-severity Debian advisory IDs. No Critical findings or stable-suite fixes were reported for these images. Public TLS, Render ingress, scheduled S3 backups and off-host recovery must be accepted in the owner's environment. [Operator checklist](DEPLOYMENT.md)

### Container advisories and reachability

The review used the Debian tracker for each ID, fresh stable apt indexes, source inspection and snapshots of the running services' memory maps. Compose ran both applications as UID 10001, with zero effective Linux capabilities, no controlling terminal and `NoNewPrivs=1`. These observations describe the exercised workflows. They do not establish whole-program unreachability or the hosted service's sandbox settings.

| Debian source and installed version | Affected binary packages from the scan | Runtime assessment |
|---|---|---|
| ncurses `6.5+20250216-2` | `libncursesw6`, `libtinfo6`, `ncurses-base`, `ncurses-bin` | HTTP serving and document processing have no terminal UI or terminfo import. Neither process snapshot showed these libraries. Interactive maintenance tools have a different exposure. [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) |
| OpenSSL `3.5.9-1~deb13u1` | `libssl3t64`, `openssl-provider-legacy`; the API also ships the `openssl` package | The API loaded system libssl/libcrypto and separately bundled psycopg crypto libraries. The two advisories concern QUIC. The tested path used HTTP over TCP and PostgreSQL. No application QUIC listener or client was identified. Public TLS termination still needs host verification. [CVE-2026-107494](https://security-tracker.debian.org/tracker/CVE-2026-107494) · [CVE-2026-124709](https://security-tracker.debian.org/tracker/CVE-2026-124709) |
| SQLite `3.46.1-7+deb13u2` | `libsqlite3-0` | The release used PostgreSQL. SQLite was absent from both sampled process maps. The application accepts PDF, DOCX and TXT and has no route to import a SQLite database or apply session changesets. Native SQLite development is a separate configuration. [FTS5 advisory](https://security-tracker.debian.org/tracker/CVE-2026-119373) · [FTS5 index advisory](https://security-tracker.debian.org/tracker/CVE-2026-119374) · [Session advisory](https://security-tracker.debian.org/tracker/CVE-2026-119379) |
| systemd `257.13-1~deb13u1` | `libsystemd0`, `libudev1` | The affected home-management service was absent in both images. PID 1 was Uvicorn or Next.js. The application has no home-record management workflow. [CVE-2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742) |
| acl `2.3.2-2` | `libacl1` | No application ACL-changing operation was found, and libacl was absent from both PID 1 samples. Privileged filesystem administration and host mounts fall outside this check. [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369) |
| util-linux `2.41.5-0+deb13u1` | `bsdutils`, `libblkid1`, `liblastlog2-2`, `libmount1`, `libsmartcols1`, `libuuid1`, `login`, `mount`, `util-linux` | The API loaded libuuid. The cited paths concern mount helpers, mount processing and namespace/cgroup management. No request path invokes these operations. The Compose app containers lack effective capabilities; confirm equivalent restrictions at the host. [Mount helpers](https://security-tracker.debian.org/tracker/CVE-2026-76642) · [Namespace handling](https://security-tracker.debian.org/tracker/CVE-2026-78408) · [Mount path handling](https://security-tracker.debian.org/tracker/CVE-2026-78409) · [Bind mounts](https://security-tracker.debian.org/tracker/CVE-2026-78410) |
| perl `5.40.1-6+deb13u1` | `perl-base` | Perl's affected Archive::Tar module could not be loaded in either image. The supported document and PPTX workflows do not invoke Perl TAR handling. [CVE-2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538) |

The tracker listed trixie as vulnerable for all 13 IDs. Apt reported no pending upgrades in either freshly rebuilt image. The API now explicitly tracks Python 3.12 on trixie. The Node build retains Node 22 and the standalone Debian runtime. Importing unstable-suite packages would introduce a different compatibility and support baseline. Recheck the stable suite and rescan on the day of publication.

| Rebuilt image | Local image ID prefix | Trivy High / Critical | Fix-listed rows |
|---|---|---:|---:|
| API | `81d1081e7ca3` | 53 / 0 | 0 |
| Frontend | `b50b53702d7e` | 50 / 0 | 0 |
| Scheduled backup | `1010b574339a` | 0 / 0 | 0 |

Counts are package/advisory pairs. The app images share the same 13 IDs. The first backup candidate inherited a server privilege helper and an older XML library and had 32 High and one Critical finding. The final Alpine 3.24 runner installs the PostgreSQL 16 client from its stable repository, AWS CLI and OpenSSL. It passed a fresh upload and restore after that change. The scans covered High and Critical severities; they do not cover the managed database or Render infrastructure.

### Deployment and recovery verification

- Compose configuration and the current Render JSON schema passed. The API and database had no published host ports. All three Compose services were healthy. The production database driver was PostgreSQL and Alembic reported `0002 (head)` with no drift. Same-origin browsers used the private API proxy; CORS now defaults to an empty allowlist. The loopback health, HttpOnly/Secure/SameSite=Lax flags and lack of a cross-origin allowance were checked.
- The backup job uploaded a synthetic custom-format dump to a local S3 emulator using database-scoped read grants. The retrieved SHA-256 matched, `pg_restore` succeeded in a new empty database, and whole-table row counts and content fingerprints matched for the migration table and all eight app tables. A nonexistent bucket failed the job. The configured 30-day lifecycle policy was accepted by the emulator. Calendar expiry, AWS IAM, real S3 delivery, monitoring and a scheduled run remain unverified.
- A fresh Chrome run performed the judge workflow, and the exact downloaded PPTX opened in Microsoft PowerPoint 15.0 with eight slides and one editable chart. A separate reader verified the 99% edited claim, 46% source and native chart, and conflicting evidence in speaker notes. Public HTTPS judging remains pending.

## Competition release review · 2 December 2026

**Decision.** The candidate passed local judging and recovery acceptance. Public release still needs security sign-off on the remaining Debian advisories, owner provisioning and an HTTPS rehearsal at the real judging URL. The earlier findings below refer to their dated snapshots. Use the current operator checklist for hosting, exact variables, migrations, backups and judging steps. [Deployment checklist](DEPLOYMENT.md)

| Priority | Outcome |
|---|---|
| Concurrent save and export | Export checks the requested revision before reading. After materializing the deck, slides and evidence, it reads the revision directly from the database again. Every edit reserves a monotonically increasing revision in the same transaction as its data. An intervening commit returns 409 before rendering or recording an export. An edit after materialization can safely coexist with an export of the earlier snapshot. A synchronized two-request test passed on SQLite and PostgreSQL 16. The rejected request created no job. The retry exported the new title and matching claim notes. |
| AI provider errors | The adapter validates the outer completion envelope, the inner schema and the approved slide titles and layouts. Eleven malformed-body or HTTP-error cases exercised retry and local slide fallback. A valid response with additional provider metadata passed. The timeout and foreign-reference regressions also passed. Paid inference was not exercised. |
| Agenda and appendix | The keyless generator keeps the existing six-entry slide layout. When it selects six from a longer list it labels the slide **Selected topics** or **Selected source sections**. A 12-slide regression checked both labels in the API model and in the reopened PowerPoint. The full deck remains editable and each slide's evidence is available in Verification. Older downloaded decks retain their original labels. |
| Backup and recovery | A PostgreSQL custom-format dump restored into a separate empty database. The same anonymous session recovered the four originals with matching hashes, deck revision, order, slide content, verification records and export history. A new export reopened with its native chart. A second session received 404 for that deck. Managed recovery, off-host backup scheduling and public DNS cutover still need the host operator. |
| Container and Blueprint configuration | Both production images built. All three Compose services reported healthy. Only the web container published a loopback port. Both application processes ran non-root. The web server reached the API through the Blueprint-style private hostport with an overridden listening port. The official Render JSON schema and local service/database references validated. No Render provisioning was attempted. |
| Keyless demo and samples | The production API had no provider key. All three packaged originals matched the corresponding downloads byte-for-byte. The energy sample produced a 12-slide deterministic deck with 22 claim results and an editable PPTX. |

### Security review and remaining exposure

- The API authorizes private resources by their session owner. It stores a digest of the browser token and sets HttpOnly and SameSite=Lax. With production configuration the proxied response also set Secure. The existing suites covered cross-workspace isolation, file validation, upload bounds, stale writes and safe export handling. Local Chrome accepted the Secure cookie on loopback. Public TLS termination and the chosen domain are still unverified.
- Rate-limit bookkeeping now caps active buckets and expires idle entries. The regression checked rejection at capacity while an existing bucket remained usable. The limits are per process, session creation behind a proxy can share a peer budget, and anonymous users can start new workspaces. Set ingress and storage limits for the event's audience. Native PDF processing runs inside the API process.
- The competition Blueprint uses private API ingress, restricted database ingress and paid compute. Keep the provider key unset for public judging. Enabling it sends document text to the provider. The upload UI discloses this. An enabled-provider deployment also needs an enforceable spending limit and the operator's data-handling decision.
- The npm audit reported zero advisories. A version-specific PyPI check of all 32 installed packages before runtime-installer removal reported zero active advisories. Common key signatures were absent from tracked text across six baseline commits. This was a signature scan with finite coverage.
- Trivy 0.77.0 initially reported two critical package findings in the web image and fixable high findings in both images. The final images apply distribution updates. The standalone frontend ships the Node binary without npm, Yarn or Corepack. The Python runtime excludes pip and its bootstrap bundle. Final scans reported **0 critical**, **53 high package findings in the API** and **50 in the frontend**. Both lists correspond to the same **13 distinct Debian advisories**, with no fixed version listed by the scanner. Reachability was not established. Review the residual exposure or choose a suitable patched base before approving public release.
- Residual IDs from both final images were `CVE-2025-69720`, `CVE-2026-107494`, `CVE-2026-119373`, `CVE-2026-119374`, `CVE-2026-119379`, `CVE-2026-124709`, `CVE-2026-16742`, `CVE-2026-54369`, `CVE-2026-76642`, `CVE-2026-78408`, `CVE-2026-78409`, `CVE-2026-78410` and `CVE-2026-9538`. Rescan the exact images selected by the host. Managed PostgreSQL and the host infrastructure have separate patch responsibilities.

## Critical bug sprint · 1 December 2026

All four reported regressions passed on the local release candidate. The suite now contains 58 backend tests and five browser workflows. The public release remains pending.

| Defect | Root cause and change | Observed result |
|---|---|---|
| Wrong regional attribution | The index matched wording across the whole document and reused verdicts across slide contexts. Verification now compares claim and slide scope with the source sentence and section before granting support or reporting a numerical conflict. A generic slide can inherit the presentation's scope. | The same 46 GWh claim produced **Supported** on the North slide and **Needs Review** on the South slide when only North reported it. A different value in the matching South context produced **Conflicting**. The browser showed the North source citation on the rejected attribution. |
| Missing exception or negation | Storage could split a sentence after “met”. Generation and verification now share sentence boundaries and reconstruct qualifying continuations in older source segments. New evidence retains the starting segment ID and the complete passage. | Omitting an exception, condition or negation required review. The browser displayed the full southern-region exception. A regression also checked an unqualified summary followed by a qualified duplicate. |
| PowerPoint chart precision | The chart claim formatter rounded to six significant digits while export used the original float. Chart validation, claim text and export now share a 15-significant-digit decimal normalization. Percent inputs are percentage points. | Against a 46% source, 46.00004% produced **Conflicting**. Reopening the exported PPTX and reading its embedded XLSX verified the same decimal values as the claims, including 0.3 from floating-point addition. |
| Unsaved navigation | Dashboard used client-side navigation, bypassing the editor's unload handler. Dirty internal links now offer keep editing, discard, or save before leaving. Browser history and reload use native unload protection. | Chrome retained a canceled edit, discarded an explicitly abandoned edit, kept an invalid draft open after a failed save, and reopened the exact saved title after reload. Browser Back also prompted during an unsaved edit. |

Migration `0002` marks stored presentations for deterministic reverification on first evidence read or export. A regression seeded stale support, reloaded the deck, checked its original segment ID and inspected the corrected status in exported speaker notes. The migration advanced an isolated PostgreSQL 16 database from `0001` to `0002 (head)`. Alembic found no schema drift. The SQLite migration also passed.

**Final checks.** Pytest passed 58 tests in 5.62 s with one Starlette test-client deprecation warning. ESLint, TypeScript and the Next.js 15.5.29 production build exited successfully. Playwright passed five tests in 12.8 s against the production frontend, FastAPI and a temporary PostgreSQL database. The previous 37 backend tests and two browser workflows are included in those totals.

**Remaining limits.** Scope and qualifier recognition use English wording and a finite place-name vocabulary. Ambiguous geography can still need human review. Office validation here reopened the native chart and its workbook programmatically. Browser regressions ran in Chrome. The six-entry agenda and appendix limit, possible simultaneous edit/export race, provider-envelope handling, and hosted HTTPS, recovery and retention checks from the baseline remain open. Local startup commands and the deployment file inventory appear below.

## Historical review of baseline `5c90683`

The findings and line numbers below describe the original review, before the sprint fixes.

**Release decision — hold public deployment.** The local document-to-PowerPoint workflow works. Three additional correctness checks produced false support for claims, and an editor navigation check lost an unsaved change. The existing automated suites passed.

**Reviewed snapshot:** `main` at `5c90683`. Git showed a clean tree on entry. There was no pending 59-file diff to identify, so the review covered the full tracked snapshot of 77 files: 20 backend, 36 frontend and 21 other files. The inventory is at the end. Testing used fresh anonymous workspaces in the existing local installation. The review added this report and used ignored local QA output. No application fixes, public deployment or GitHub publication were performed.

## Findings by release impact

| Priority | Observed behavior | Required correction and acceptance check |
|---|---|---|
| P1 — source scope | A slide titled **South region** asserted “Production reached 46 GWh in 2025.” The sole matching sentence belonged to **North region**. The verifier returned **Supported** and cited North. The quote and its location were real, but the slide attributed the figure to the wrong region. | Preserve the selected source context through generation and editing. Compare the subject/scope of the slide with the source when interpreting a claim. When they disagree or attribution is ambiguous, require review. Repeat the two-region case in the UI and export. |
| P1 — missing qualification | A source sentence read “The target was met except in the southern region.” A storage boundary fell after “met”. The verifier accepted “The target was met.” as **Supported**, quoting just that fragment. | Segment on sentence boundaries or retain offsets and reconstruct the complete sentence before granting support. Require the qualified sentence to remain traceable across a chunk boundary. |
| P1 — chart precision | With the independent wind bullet removed, the native exported chart contained **46.00004**. Its generated claim said **46%** and was marked **Supported** against the source's 46%. The chart-claim formatter uses six significant digits. | Compare the stored numeric value, unit and period before formatting for display. If rounding is intentional, make its precision explicit and consistent in the chart, claim and export. Test values on both sides of a rounding boundary. |
| P2 — unsaved edits | Changed a slide title, followed **Dashboard**, then reopened the same deck. The draft title was gone. Save/reload and slide reordering worked when Save was used. The editor listens to browser unload events, while sidebar links use client-side navigation. | Protect dirty internal navigation or persist a recoverable draft. Test Dashboard, Documents and browser navigation with both saved and unsaved edits. |
| P2 — incomplete agenda and appendix | The committed 12-slide sample rendered in PowerPoint with six agenda entries and six sources in its appendix. Later sections, including Member participation and Next reporting period, appear in the body. Generation slices both lists to six. Individual slide footers and notes still carry evidence. | Make the agenda/appendix complete or explicitly label the selection. Test the 12-slide sample and verify every referenced section remains discoverable. |

Code locations: `backend/app/main.py:336` and `:351` for document-wide matching, `backend/app/processing.py:46` and `backend/app/evidence.py:55` for split sentences, `backend/app/evidence.py:148` for chart claim formatting, `frontend/components/Editor.tsx:62` for navigation protection, and `backend/app/generation.py:118` and `:124` for list truncation.

**Additional risks identified by inspection**

- Export reads deck metadata, evidence and slides in separate queries. Its revision check compares the already-loaded deck object. An edit committed between reads could put a different slide revision into an export. Stale requests made *after* an edit returned 409 in the automated suite. A simultaneous-edit export needs a dedicated test and a consistent database snapshot. See `backend/app/main.py:419` and `:595`.
- The OpenAI adapter validates the generated content but assumes the outer provider response has the expected container types. A malformed envelope can raise a type error outside its fallback handler. Timeout and invalid-reference fallback passed with mocks. A separate malformed-envelope runtime check was not executed because automatic approval review reached its usage limit. No paid inference was used. See `backend/app/generation.py:172`.
- Private uploads can send text to OpenAI whenever the operator sets a server key. The README discloses this, but the upload form labels the document private without communicating that transfer at selection time. Before enabling paid inference publicly, disclose processing at upload and set an enforceable spending limit.

## Completed features and test evidence

| Check performed on this review | Result |
|---|---|
| Linux backend suite in a disposable test container | **37 passed**, 1 Starlette HTTPX test-client deprecation warning, 7.98 s. Uses temporary SQLite databases for API cases. |
| Frontend lint, route type generation, TypeScript and Next.js production build | All exited successfully. Next.js 15.5.29 built the public routes and the dynamic creation, deck and proxy routes. |
| Committed Playwright suite against the existing Compose/PostgreSQL app | **2 passed** in 11.0 s using headless Chrome. Covered the desktop sample workflow and a private TXT upload at a 390 px mobile viewport. |
| Genuine PDF, DOCX and TXT files sent through the Next.js proxy | All accepted. Original downloads matched the input bytes. The PDF retained both page numbers, Word retained the region headings and TXT retained its section. |
| Source evidence across the three private uploads | All **23** supported result rows inspected resolved to an existing segment, a matching excerpt, and the reported page/section. These are result rows across slides, not 23 distinct facts. The separate scope test above shows why a resolvable citation alone is insufficient. |
| Numerical comparisons and ordinary API errors | The browser suite changed 46% to 99% and found **Conflicting**, with the original quote. Backend cases covered equivalent numeric formatting, changed units/dates, unsupported claims, malformed files, oversized uploads, invalid requests, cross-workspace access and stale revisions. |
| Secondary UI controls | Exercised landing anchors, sample import/change, outline/settings navigation, theme and count, slide add/move/delete, previous/next, chart category add/remove, speaker notes, save/reload, evidence-to-slide navigation, original download and document reuse. The completed supplemental run reported zero page exceptions. Two exploratory runs timed out on overly strict accessible-name selectors; both controls responded after the selectors were corrected. |
| PowerPoint export | Backend tests reopened exports and checked native text, tables, charts, workbooks, notes, slide counts and dense-content continuation slides. A fresh 8-slide export passed ZIP CRC checks and reopened with its native chart. Installed Microsoft PowerPoint opened the committed 12-slide example and rendered **12 of 12** slides. The sample contact sheet showed no obvious clipping. |
| Database and Compose | `docker compose config --quiet` succeeded. The running database and API were healthy. Alembic reported `0001 (head)` and `No new upgrade operations detected.` The existing web service was bound to loopback port 3174. |
| Dependency and Git checks | npm audit reported **0** current advisories across the frontend lockfile. Of 32 runtime-package lookups against PyPI, only the image's pip had active advisories (12 records, which may include aliases). Refresh the image packaging tool before release and rerun the audit. |

The passing suite covers all three themes, editable 8–12-slide outlines, native PPTX downloads, anonymous-workspace isolation and saved slide order. It does not cover the three false-support cases. The PowerPoint visual check covered the supplied example; it does not certify all possible manual layouts or Office versions.

## Architecture, security and configuration

The browser calls the Next.js same-origin proxy. It forwards a limited header set and the workspace cookie to a server-configured FastAPI origin. FastAPI owns document validation, source segments, generation, verification and export. SQLAlchemy and Alembic manage the eight entities. PostgreSQL stores originals and generated data in Compose. SQLite is supported for single-process local use.

- The API generates high-entropy workspace tokens, stores digests and authorizes document/deck access against ownership. The cookie uses HttpOnly and SameSite=Lax. Render configures Secure. The 90-day expiry is a browser cookie setting; the user row has no corresponding server-enforced expiry or revocation workflow.
- Write requests require a custom header and check browser fetch metadata. The API limits request-body bytes before multipart parsing. It checks PDF signatures, DOCX package structure and expanded sizes, and UTF-8 text content. It rejects unsafe filenames. PDF extraction runs in the API process, and the extracted-text limit is applied after a page has been decoded. For unrestricted public uploads, set resource and storage budgets and isolate parsing failures.
- Rate limiting is process-local. Session creation behind the proxy can share a peer-IP budget across visitors. The 60-document quota is per anonymous workspace; original documents, presentations and export records have no scheduled expiry. Establish retention, backup and abuse controls appropriate to public uploads.
- Across all five reachable commits, the review scanned 92 unique Git blobs for common credential signatures and matches to configured long local secret values. It found **zero matches** and **zero tracked private-key, real .env or database paths** under the checked patterns. The real .env was Git-ignored. The lockfile check covered 418 package entries and found no issues in the examined registry URLs and integrity fields. Pattern scans cannot certify the absence of every possible secret.
- `.env.example` has blank credential fields and appropriate demo defaults. `scripts/init_env.py` safely generates a URL-safe database password on a fresh checkout. **Run the helper before creating .env.** Copying the example first leaves a blank password because the helper preserves an existing file.
- Compose consumes `POSTGRES_PASSWORD`, `WEB_PORT`, `OPENAI_API_KEY` and `OPENAI_MODEL`. It sets the API's `DATABASE_URL` and the frontend's `API_BASE_URL` internally. Native/hosted overrides include `CORS_ORIGINS`, `COOKIE_SECURE` and `DATABASE_URL`; native processes read their process environment. The frontend uses `API_BASE_URL` or Render's `API_BACKEND_HOSTPORT`. Setting `COOKIE_SECURE` in Compose's .env alone does not forward it to the API. The current Compose file is configured for loopback HTTP.
- README, AGENTS, ARCHITECTURE and CODEX_EVIDENCE were checked against code and fresh results. Local Markdown links resolved. The evidence log accurately describes its earlier runs. The architecture's claim that complete sentences are retained needs qualification until the chunk-boundary defect is fixed.

## Deployment blockers and limitations

**Before a public release:** fix the three P1 evidence defects and add regression tests at both claim and export level. Address silent draft loss before asking users to do substantial manual editing. A controlled local demo can use the supplied sample and manual source inspection today.

For a hosted release, the owner still needs to provision the repository and hosting, choose storage retention and backup, and rehearse HTTPS cookies, proxy routing, uploads and downloads on the chosen host. The Render Blueprint declares a paid Starter API, a free frontend and free PostgreSQL. Its hostport and database connection references match the documented types. The API is declared as a web service and can have public ingress even though the frontend uses its private address. Render's free PostgreSQL offering expires after 30 days and lacks managed backups. The Blueprint was reviewed statically; GitHub Actions and Render were not run remotely. [Blueprint fields](https://render.com/docs/blueprint-spec) · [Private networking](https://render.com/docs/private-network) · [Free database limits](https://render.com/docs/free)

Other MVP limits include text-layer PDFs only, no OCR or PDF export, an 8 MiB upload ceiling, single-document decks, extractive demo generation and browser-cookie-dependent workspace recovery. The optional semantic review is capped at two uncertain claims per explicit verification run.

## Exact local run commands

From PowerShell on this machine, Docker Desktop's Linux engine must be running. The existing checkout already has its generated local .env.

```powershell
Set-Location -LiteralPath 'D:\ProofDeck AI'
docker compose config --quiet
docker compose up --build --detach --wait
docker compose port web 3000
```

For a **fresh checkout**, run `python scripts/init_env.py` from the repository root before the Compose commands. This one-time helper requires Python 3. The default frontend address is [localhost:3000](http://localhost:3000). The reviewed checkout uses [127.0.0.1:3174](http://127.0.0.1:3174). Use `docker compose stop` to pause the stack and preserve the database volume.

To repeat the checks with installed Chrome on this machine:

```powershell
Set-Location -LiteralPath 'D:\ProofDeck AI'
docker compose --profile test run --build --rm --no-deps tests
docker compose exec -T api python -m alembic current
docker compose exec -T api python -m alembic check
Set-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
$env:PLAYWRIGHT_CHANNEL = 'chrome'
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:3174'
npm.cmd run e2e
```

## Files required for deployment

| Purpose | Files/directories |
|---|---|
| Frontend Docker image | `frontend/Dockerfile`, `frontend/.dockerignore`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/app/`, `frontend/components/`, `frontend/lib/`, TypeScript/Next configuration and frontend build/lint/PostCSS/Tailwind configuration. Use `frontend/` as the build context. |
| Backend Docker image | Repository root as build context, `.dockerignore`, `backend/Dockerfile`, `backend/requirements.txt`, `backend/__init__.py`, `backend/app/`, `backend/migrations/`, `alembic.ini` and all three reports in `sample_data/`. |
| Local orchestration | `docker-compose.yml`, `scripts/init_env.py` and a locally generated .env. Keep its password with the corresponding PostgreSQL volume. |
| Render | `render.yaml` plus the frontend/backend build inputs above. Supply optional AI secrets through the host's secret settings. |
| Verification and handoff | `backend/tests/`, `backend/requirements-dev.txt`, `frontend/tests/`, `frontend/playwright.config.ts`, `.github/workflows/checks.yml`, the project guides and `examples/renewable-energy-outlook.pptx`. These support testing and evaluation. |

## Reviewed file inventory

```text
.dockerignore
.env.example
.github/workflows/checks.yml
.gitignore
AGENTS.md
API_DOCUMENTATION.md
ARCHITECTURE.md
CHANGELOG.md
CODEX_EVIDENCE.md
DEPLOYMENT.md
IMPLEMENTATION_PLAN.md
README.md
TESTING.md
alembic.ini
backend/Dockerfile
backend/__init__.py
backend/app/__init__.py
backend/app/database.py
backend/app/evidence.py
backend/app/exporter.py
backend/app/generation.py
backend/app/main.py
backend/app/processing.py
backend/app/schemas.py
backend/migrations/env.py
backend/migrations/script.py.mako
backend/migrations/versions/0001_initial_workspace_document_presentation_.py
backend/requirements-dev.txt
backend/requirements.txt
backend/tests/test_evidence.py
backend/tests/test_exporter.py
backend/tests/test_processing.py
backend/tests/test_provider.py
backend/tests/test_workflow.py
docker-compose.yml
examples/renewable-energy-outlook.pptx
frontend/.dockerignore
frontend/Dockerfile
frontend/app/api/[...path]/route.ts
frontend/app/create/page.tsx
frontend/app/decks/[id]/page.tsx
frontend/app/documents/page.tsx
frontend/app/globals.css
frontend/app/icon.svg
frontend/app/layout.tsx
frontend/app/page.tsx
frontend/app/workspace/page.tsx
frontend/components.json
frontend/components/Brand.tsx
frontend/components/Create.tsx
frontend/components/Dashboard.tsx
frontend/components/Editor.tsx
frontend/components/EvidencePanel.tsx
frontend/components/HeroPreview.tsx
frontend/components/SampleCards.tsx
frontend/components/Shell.tsx
frontend/components/SlidePreview.tsx
frontend/components/hero-preview.css
frontend/components/ui/button.tsx
frontend/eslint.config.mjs
frontend/lib/api.ts
frontend/lib/model.ts
frontend/lib/utils.ts
frontend/next-env.d.ts
frontend/next.config.mjs
frontend/package-lock.json
frontend/package.json
frontend/playwright.config.ts
frontend/postcss.config.mjs
frontend/tailwind.config.ts
frontend/tests/studio.spec.ts
frontend/tsconfig.json
render.yaml
sample_data/business.txt
sample_data/energy.txt
sample_data/technology.txt
scripts/init_env.py
```
