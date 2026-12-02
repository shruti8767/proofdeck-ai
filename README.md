# ProofDeck AI

Turn documents into presentations you can trust.

ProofDeck creates an editable PowerPoint from a PDF, Word document or text file. Open a slide's evidence view to compare its claims with the original passages. The entire sample workflow runs locally without registration or an API key.

## Start locally with Docker

Requires Docker Compose and Python 3 for the one-time local configuration helper. From the repository root:

```sh
python scripts/init_env.py
docker compose up --build --detach --wait
```

Open [ProofDeck Studio](http://localhost:3000) on the default port. If .env sets WEB_PORT, use the address printed by `docker compose port web 3000`. The web interface, document API and PostgreSQL database run in separate containers. Only the web interface binds a loopback port. Use `docker compose stop` to pause the app while preserving data. The [deployment guide](DEPLOYMENT.md) also covers running Python and Next.js directly.

## Five-minute demo

1. Select **Try the demo** on the landing page to import the fictional renewable energy report.
2. Choose **Modern Dark**, generate the outline and edit a heading.
3. Generate the slides and select **Generation mix**. Inspect the native chart data and bullets.
4. Change the wind claim from **46%** to **99%**, retaining its subject, units and year. Save changes.
5. Open **Verification** and select **Conflicting**. Read the original 46% passage and its section reference.
6. Export the PowerPoint and edit its text or chart in a compatible presentation editor. **Details** contains the original document, and **Dashboard** reopens the saved presentation.

The library also includes fictional business performance and edge computing reports. Private uploads use the same editor. For an image-only PDF, add a searchable text layer before upload.

The prebuilt example illustrates the original deck layout. Generate the energy sample in the app to see the current verification results and agenda labels. [Example PowerPoint](examples/renewable-energy-outlook.pptx) · [Energy source report](sample_data/energy.txt)

## What ships

- PDF, DOCX and UTF-8 TXT ingestion with immutable, ordered source segments and a downloadable original.
- Configurable 8–12-slide outlines, three presentation themes, editable titles, bullets, chart values and speaker notes, plus add, delete and reorder operations.
- Five claim statuses with source excerpts, locations, methods and explanations. Saves recalculate evidence. Concurrent edits use revision checks.
- Native 16:9 PowerPoint with text boxes, shapes, lists, tables and charts. Export reopens each file before delivery. Very dense slides may gain continuation pages.
- A dashboard and document library scoped to an anonymous browser cookie. Use the same browser profile and origin to reopen saved work.

## Generation and evidence

Samples always use the deterministic engine. Private uploads also use it by default. A server-side `OPENAI_API_KEY` enables optional model-assisted outlines, slides and selected semantic reviews. The UI identifies the engine. Configuring OpenAI sends selected document text to that service. Local extraction and deterministic verification retain all source segments within the documented limits.

The verifier treats matching wording, units and reporting period conservatively. Related wording can locate a passage for review. Human review remains necessary for interpretation, source accuracy and publication. Presentation export supports PPTX. A PDF download and OCR are outside this MVP.

## Project guides

- [Architecture and evidence rules](ARCHITECTURE.md)
- [API documentation](API_DOCUMENTATION.md)
- [Testing and browser rehearsal](TESTING.md)
- [Local deployment and hosting](DEPLOYMENT.md)
- [Contributor guide](AGENTS.md)
- [Implementation plan](IMPLEMENTATION_PLAN.md)
- [Codex evidence](CODEX_EVIDENCE.md) and [changelog](CHANGELOG.md)

## Competition handoff

Judges can run the five-minute demo from a fresh checkout using the Docker commands above. A 12-slide deck labels its agenda or source list as a selection when it exceeds six entries. Claim-level citations remain available in Verification and exported notes. A conflicting concurrent save during export returns HTTP 409. Reload the saved deck and export its current revision.

The owner can use the deployment checklist to configure the public HTTPS frontend, private Python API, persistent PostgreSQL database, migrations, health checks and recovery. The public URL is pending owner provisioning. [Deployment checklist](DEPLOYMENT.md) · [Release evidence](CODEX_EVIDENCE.md)
