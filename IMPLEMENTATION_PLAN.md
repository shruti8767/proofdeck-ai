# Competition implementation plan

| Deadline | Milestone | Exit check |
|---|---|---|
| Day 1 | Inspect tooling, bootstrap Git, document architecture, choose same-origin API routing and anonymous workspace isolation | Repository and plan committed |
| Days 2–3 | Build relational schema, versioned migration, bounded PDF/DOCX/TXT ingest and three sample reports | Parser and isolation tests pass, pages and sections survive round-trip |
| Days 4–5 | Implement outline configuration, editable structured slides, deterministic provider and optional OpenAI service | All themes generate 8–12 slides without credentials |
| Days 6–7 | Build editor, reorder/save actions, claim extraction and conservative evidence matching | Edits persist and numeric mutations lose support |
| Days 8–9 | Build evidence inspection and editable PowerPoint themes | Export reopens and reflects edited slide content |
| Day 10 | Complete public entry page, dashboard, upload progress and interactive sample workflow | Browser completes sample-to-export journey |
| Day 11 | Add CI, Compose, PostgreSQL configuration, security review and regression tests | Record actual test runs and build results |
| Day 12 | Publish where authenticated infrastructure is available and rehearse competition demo | Record repository URL, deployment URL and verified limitations |

Build the vertical workflow first. PDF download is optional. Use SQLite for local development and PostgreSQL for hosted deployments. The same FastAPI service and data model serve public sample imports and private uploads, with per-session ownership for both.
