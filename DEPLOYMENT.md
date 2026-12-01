# Deployment

## Docker Compose

Run from the repository root with Docker Desktop's Linux engine or Docker Engine and Compose enabled.

```sh
python scripts/init_env.py
docker compose up --build --detach --wait
docker compose ps
```

The configuration helper creates a random PostgreSQL password in the ignored local .env file and preserves existing configuration. Open [the local app](http://localhost:3000). Set WEB_PORT in .env to choose a different loopback port. SQL migrations run before FastAPI starts. The API and database have health checks. A named volume stores PostgreSQL data across restarts.

Use `docker compose logs --tail 60 api web` for diagnostics and `docker compose stop` to release runtime resources. Preserve the database volume and password together.

## Native development

Use Python 3.12 and Node.js 22 LTS. Create a virtual environment in the project and activate it.

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
python -m alembic upgrade head
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal.

```sh
cd frontend
npm ci
npm run dev
```

The native API defaults to an ignored SQLite database in the current working directory. On Windows, PyMuPDF requires the Microsoft Visual C++ x64 runtime. The Node server reads API_BASE_URL at runtime and defaults to http://127.0.0.1:8000.

## Optional OpenAI provider

Set OPENAI_API_KEY and OPENAI_MODEL on the Python server. Leave the key empty for deterministic generation. Native processes read the process environment. Compose supplies values from .env. Samples always use the deterministic engine. Model errors and timeouts fall back to local generation. Provider prompts include the document text used for generation.

## Public hosting preparation

The owner intends to create the public GitHub repository and configure hosting after local acceptance. The repository includes a Render Blueprint for a Docker web frontend, a Python Docker API and PostgreSQL. The API uses a Starter instance for private networking, which may incur charges. Review service plans, availability and database retention in the provider console before provisioning. The frontend resolves the API via a Render service reference; the database connection uses a database reference. The Blueprint enables Secure cookies.

For an equivalent host, point the Next.js server's API_BASE_URL at FastAPI, set DATABASE_URL to PostgreSQL and COOKIE_SECURE=1 on the API, run migrations, and expose the frontend via HTTPS. Use a persistent database, encrypted connections when crossing public networks, restricted ingress, and provider secret storage. Inspect [Render's Blueprint reference](https://render.com/docs/blueprint-spec) for host-specific fields.

## Release rehearsal

Open the hosted site in a fresh browser profile. Import a sample, generate a deck, edit a number, inspect its evidence and reopen an exported PPTX. Check isolation using a second profile. Run migrations and the test suite against the target deployment, confirm HTTPS and add the actual public URLs to the README.
