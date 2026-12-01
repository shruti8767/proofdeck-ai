# Architecture

## Runtime

The Next.js App Router renders the public landing page and serves the React workspace. A same-origin route forwards API requests to FastAPI over a fixed, server-configured origin. Only approved headers and the workspace cookie cross this boundary. FastAPI owns ingestion, evidence, revisions and export. PostgreSQL persists the Compose deployment. SQLite supports single-process development.

## Data model

Every entity has a UUID and creation/update timestamps. User rows represent anonymous workspaces and store the digest of a high-entropy session cookie. Documents belong to a user and contain the original bytes, extracted summary and sample flag. Ordered DocumentSegment records retain text and section or PDF page. Presentations reference one document and own structured Slide rows. A slide owns Claim records with VerificationResult evidence links. ExportJob records capture the exported revision and byte count. Alembic revision 0001 creates the eight tables, foreign keys and indexes.

## Document boundary

The API limits request bodies before multipart parsing, restricts filename characters and caps original files at 8 MiB. PDF ingestion requires a PDF signature and a readable, unlocked document of up to 300 pages. DOCX checks ZIP entry count (2,000), expanded size (32 MiB) and required document parts. Paragraph headings and table rows retain section context. TXT requires UTF-8 and rejects binary controls. Normalization and segmentation preserve the source text within 600,000 characters and 1,500 segments. Inputs exceeding bounds receive an explicit rejection. Originals remain available to the owning session.

## Providers

The local engine selects passages throughout the document, prepares an editable outline, and builds structured slides from source sentences. Presentation count limits how many passages appear in a deck. Summary text is an extractive preview. The OpenAI adapter uses bounded HTTP requests, one retry and Pydantic validation. Sample imports always use deterministic generation. Unknown source IDs, wrong outline lengths and unexpected provider output are rejected or trigger a labeled fallback. Long sources can use the local full-document selector.

## Claim verification

Each saved edit triggers claim extraction from visible text and chart data. Known structural labels are excluded. The evidence index retains complete source sentences and uses an inverted word index for candidate retrieval.

| Status | Basis |
|---|---|
| Supported | A complete sentence matches the source, including compatible numerical formatting. |
| Partially Supported | An identifiable clause matches a passage while the remaining text needs evidence. |
| Conflicting | Matching contextual wording and period contain a different quantity. |
| Needs Review | Related text, multiple differing quantities, uncertain context or disagreement between passages requires judgment. |
| Unsupported | The lookup found insufficient evidence. |

Each result stores the claim, method, explanation, excerpt and an actual segment ID when available. Semantic review can explain a candidate mismatch. It cannot promote a weak lexical match to Supported. The API returns status details to the editor and supported reference labels to slide footers. Claim-level findings are included in export notes.

## Consistency and privacy

Presentation saves use a conditional revision update inside the same transaction as slide changes and refreshed evidence. A stale client receives HTTP 409. Forged slide IDs and out-of-document outline references fail validation. Anonymous workspaces depend on possession of the browser cookie. Clearing it loses access to that workspace. Sample imports are private copies of the three bundled public examples.

The MVP runs synchronous parsing/generation and a single-process rate limiter. Larger deployments should use isolated parsing workers, shared quotas and retention controls. Session cookies use HttpOnly and SameSite=Lax. Hosted HTTPS uses Secure. Secrets and document data stay outside version control.
