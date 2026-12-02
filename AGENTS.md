# ProofDeck AI contributor guide

ProofDeck converts source documents into editable presentations. The key product invariant is that readers can inspect the exact passage behind each supported claim.

## Architecture and folders

- `frontend/` contains the Next.js 15 App Router interface and same-origin API proxy.
- `backend/app/` contains FastAPI routes, SQLAlchemy persistence, parsers, generation, verification and native PowerPoint export.
- `backend/tests/` covers document, API, isolation, verification and export behavior. `frontend/tests/` contains the browser workflow.
- `sample_data/` contains fictional reports that visitors can import into their own anonymous workspace.
- `ops/backup/` contains the PostgreSQL 16 client-only backup image, upload script and S3 lifecycle policy. The scheduled runner owns no application routes.

## Conventions

Use typed request models, structured slides and server-generated IDs. Keep source passages immutable. Validate references against stored segments. Keep templates, evidence rules and HTTP routes independently testable. Keep manual edits and evidence consistent across save, reload and export.

## Security

Authorize every document and presentation operation against the browser's anonymous session. Store only a digest of its bearer token. Keep provider credentials on the server. Treat documents and model output as untrusted data. Enforce upload and decompression bounds before parsing. Never commit user documents, SQLite files, environment files or credentials.

## Checks

Use a disposable PostgreSQL database and synthetic documents for release rehearsals. Exercise CORS through the proxy, the Secure cookie over the intended origin, and ownership after restoration. Compare backup checksums and restored data. Record the environment and whether the destination is real S3 or an emulator. Reserve public deployment, IAM changes and bucket provisioning for explicit owner approval.

Rebuild both runtime images against their supported stable suites before judging, scan the backup image as well, and record affected packages, vendor fixes and observed runtime paths. Keep the eight-stage evidence index in `CODEX_EVIDENCE.md` tied to commits, tests or dated observations. Use `DEPLOYMENT.md` for pricing assumptions, operational ownership and release gates.

Run `python -m pytest backend/tests` from the root. Under `frontend`, run `npm run lint`, `npm run typecheck`, `npm run build` and `npm run e2e`. Keep test and deployment evidence factual.
