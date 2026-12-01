# API documentation

Open [Swagger UI](http://localhost:8000/api/docs) when running the native backend. FastAPI generates the canonical schemas at `GET /api/openapi.json`. In Compose the web proxy forwards the JSON spec at [localhost:3000/api/openapi.json](http://localhost:3000/api/openapi.json).

Send `X-ProofDeck: studio` on each mutating request. First call `POST /api/session` and retain its HttpOnly cookie. JSON requests use `application/json`. All document and deck lookups enforce workspace ownership.

| Method | Route | Purpose |
|---|---|---|
| GET | /api/health | Database connectivity |
| POST | /api/session | Establish or renew an anonymous workspace |
| POST | /api/samples/{slug} | Import energy, business or technology sample |
| POST | /api/documents/upload | Upload multipart field file, up to 8 MiB |
| GET | /api/documents | List workspace documents |
| GET | /api/documents/{id} | Metadata and ordered source passages |
| GET | /api/documents/{id}/original | Download original file |
| POST | /api/presentations/generate-outline | Return editable outline and provider label |
| POST | /api/presentations/generate | Generate, persist and verify a deck from the approved outline |
| GET | /api/presentations | Recent saved decks and slide counts |
| GET | /api/presentations/{id} | Deck, slides, metadata and evidence |
| PUT | /api/presentations/{id} | Atomically save titles, theme and ordered slide list |
| POST | /api/presentations/{id}/slides | Append a slide with revision and slide payload |
| PUT | /api/presentations/{id}/slides/{slide_id} | Replace an individual slide |
| DELETE | /api/presentations/{id}/slides/{slide_id}?revision=N | Delete a slide and close position gaps |
| POST | /api/presentations/{id}/verify?revision=N | Refresh evidence, return new deck revision |
| GET | /api/presentations/{id}/verification | Retrieve stored claim-level evidence |
| POST | /api/presentations/{id}/export?revision=N | Download verified, editable PowerPoint binary |

## Generation request

```json
{
  "document_id": "00000000-0000-4000-8000-000000000001",
  "title": "Renewable energy outlook",
  "audience": "Leadership team",
  "purpose": "Briefing",
  "slide_count": 8,
  "theme": "Professional"
}
```

Use the actual uploaded document ID. Outline entries contain `title`, `layout` and `segment_ids`. Send the approved array as `outline` alongside the configuration to generate a deck. Supported theme strings are Professional, Modern Dark and Minimal Light.

For a full save, send `revision`, `title`, `theme` and `slides`. Preserve existing slide IDs, omit IDs for new slides, and arrange the array in presentation order. Each slide contains title, layout, subtitle, content, notes and optional chart data. A chart contains equal-length labels and numeric values, plus a unit. Returned verification and reference fields are read-only.

## Errors and limits

Errors include a human-readable `detail`. Status 401 means a workspace cookie is missing or expired. Status 403 indicates a request failed origin/header checks. Status 404 covers inaccessible resources. Status 409 signals a stale revision or quota. Status 413 covers oversized requests. Status 422 covers unsupported or malformed input. Status 429 includes Retry-After. Expensive operations share a 60-per-minute write budget per session in a single worker. A presentation supports 1–30 slides after editing and a workspace supports 60 documents.
