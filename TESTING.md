# Testing

## Backend and migrations

To run the suite in the Linux runtime used by deployment, run `docker compose --profile test run --build --rm tests` from the root after initializing .env. This also works on Windows hosts with native DLL restrictions.

Use an activated Python 3.12 environment at the repository root.

```sh
python -m pip install -r backend/requirements-dev.txt
python -m alembic upgrade head
python -m pytest backend/tests -q
```

Parser tests construct PDF and DOCX files in memory, check references and validate malformed, empty, oversized and unsupported inputs. API tests use temporary SQLite databases and isolated cookies. The suite checks themes, slide count, outline editing, CRUD, ordering, stale revisions, evidence freshness, ownership and downloads. Export tests reopen PPTX bytes and inspect title text, notes, tables, charts and embedded workbooks. Provider tests use simulated failures and invalid references without calling a paid service.

## Frontend

From frontend:

```sh
npm ci
npm run lint
npm run typecheck
npm run build
```

## Browser workflow

Start the application with Compose. In frontend, install Chromium once and run Playwright.

```sh
npx playwright install chromium
npm run e2e
```

To use an already installed Google Chrome in PowerShell:

```powershell
$env:PLAYWRIGHT_CHANNEL = "chrome"
npm run e2e
```

PLAYWRIGHT_BASE_URL overrides the default http://127.0.0.1:3000. Tests create new anonymous workspaces and do not touch existing browser sessions. The desktop case imports an energy report, edits the outline, changes a statistic, checks its conflicting evidence, downloads a PowerPoint and reopens the deck. The mobile case uploads a real text file, generates slides and checks horizontal overflow at 390 px.

See [Codex evidence](CODEX_EVIDENCE.md) for observed local results. The GitHub Actions workflow defines backend, frontend and Compose/browser jobs for the future repository.
