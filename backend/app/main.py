import os
import re
import secrets
import time
from collections import OrderedDict, defaultdict, deque
from pathlib import Path
from threading import Lock
from urllib.parse import quote
from uuid import UUID

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, defer

from .database import (
    Claim,
    Document,
    DocumentSegment,
    ExportJob,
    Presentation,
    Slide,
    User,
    VerificationResult,
    digest,
    now,
    session_db,
)
from .evidence import RELATED_PASSAGE, EvidenceIndex, slide_claims
from .exporter import export_pptx
from .generation import (
    LABELS,
    DemoProvider,
    OpenAIProvider,
    energy_chart,
    generate,
    provider,
)
from .processing import MAX_FILE, InvalidDocument, extract
from .geography import heading_locations
from .schemas import Chart, Config, DeckEdit, Generate, SingleEdit

app = FastAPI(
    title="ProofDeck AI",
    version="1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
COOKIE = "proofdeck_workspace"
VERIFICATION_VERSION = 2
SAMPLES = {
    "energy": "Renewable energy outlook",
    "business": "Business performance review",
    "technology": "Edge computing research brief",
}
SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_data"
db_dep = Depends(session_db)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "X-ProofDeck"],
)
rate = OrderedDict()
MAX_RATE_BUCKETS = 2048
rate_lock = Lock()


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT"):
            return await self.app(scope, receive, send)
        cap = MAX_FILE + 32768 if scope["path"].endswith("/upload") else 192 * 1024
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            block = message.get("body", b"")
            if len(chunks) + len(block) > cap:
                return await JSONResponse(
                    {"detail": "Request exceeds the size limit."}, 413
                )(scope, receive, send)
            chunks.extend(block)
            if not message.get("more_body"):
                break
        consumed = False

        async def replay():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(chunks), "more_body": False}

        await self.app(scope, replay, send)


app.add_middleware(BodyLimit)


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method in {"POST", "PUT", "DELETE"}:
        if (
            request.headers.get("x-proofdeck") != "studio"
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse(
                {"detail": "A same-origin workspace request is required."}, 403
            )
        clock = time.monotonic()
        token = request.cookies.get(COOKIE, "")
        peer = request.client.host if request.client else "local"
        key = (
            ("session", digest(token))
            if token and request.url.path != "/api/session"
            else ("ip", peer)
        )
        with rate_lock:
            while rate and next(iter(rate.values()))[-1] <= clock - 60:
                rate.popitem(last=False)
            bucket = rate.get(key)
            if bucket is None:
                bucket = deque()
            while bucket and bucket[0] <= clock - 60:
                bucket.popleft()
            if len(bucket) >= 60 or (key not in rate and len(rate) >= MAX_RATE_BUCKETS):
                return JSONResponse(
                    {"detail": "Too many requests. Try again in one minute."},
                    429,
                    headers={"Retry-After": "60"},
                )
            bucket.append(clock)
            rate[key] = bucket
            rate.move_to_end(key)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse(
        {"detail": "Invalid request. Check the field lengths, values and identifiers."},
        422,
    )


@app.exception_handler(InvalidDocument)
async def invalid_document(request, exc):
    return JSONResponse({"detail": str(exc)}, 422)


def user(request: Request, db: Session = db_dep):
    token = request.cookies.get(COOKIE, "")
    account = (
        db.scalar(select(User).where(User.token_digest == digest(token)))
        if token
        else None
    )
    if not account:
        raise HTTPException(401, "Open a workspace to continue.")
    return account


owner = Depends(user)


@app.post("/api/session")
def session(request: Request, response: Response, db: Session = db_dep):
    token = request.cookies.get(COOKIE, "")
    if not token or not db.scalar(
        select(User.id).where(User.token_digest == digest(token))
    ):
        token = secrets.token_urlsafe(32)
        db.add(User(token_digest=digest(token)))
        db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=os.getenv("COOKIE_SECURE") == "1",
        samesite="lax",
        max_age=60 * 60 * 24 * 90,
    )
    return {"ready": True}


def owned(db, model, key, account):
    row = db.scalar(
        select(model).where(model.id == str(key), model.user_id == account.id)
    )
    if row is None:
        raise HTTPException(404, "Resource not found in this workspace.")
    return row


def segments(db, doc_id):
    return db.scalars(
        select(DocumentSegment)
        .where(DocumentSegment.document_id == doc_id)
        .order_by(DocumentSegment.position)
    ).all()


def slides(db, deck):
    return db.scalars(
        select(Slide).where(Slide.presentation_id == deck.id).order_by(Slide.position)
    ).all()


def doc_meta(doc):
    return dict(
        id=doc.id,
        name=doc.name,
        title=doc.title,
        summary=doc.summary,
        sample=doc.sample,
        created_at=doc.created_at,
    )


def store_doc(db, account, name, raw, sample=False, title=None):
    if (
        db.scalar(select(func.count(Document.id)).where(Document.user_id == account.id))
        >= 60
    ):
        raise HTTPException(409, "This workspace has reached its 60-document limit.")
    parts = extract(name, raw)
    doc = Document(
        user_id=account.id,
        name=name,
        title=title or Path(name).stem,
        original=raw,
        sample=sample,
        summary=DemoProvider().analyze_document(parts),
    )
    db.add(doc)
    db.flush()
    db.add_all(
        DocumentSegment(document_id=doc.id, position=i, **vars(s))
        for i, s in enumerate(parts)
    )
    db.commit()
    return doc_meta(doc)


@app.get("/api/health")
def health(db: Session = db_dep):
    db.execute(select(1))
    return {"status": "ok"}


@app.post("/api/documents/upload", status_code=201)
def upload(file: UploadFile = File(...), db: Session = db_dep, account=owner):
    raw = file.file.read(MAX_FILE + 1)
    if len(raw) > MAX_FILE:
        raise HTTPException(413, "Choose a file up to 8 MB.")
    return store_doc(db, account, file.filename, raw)


@app.post("/api/samples/{slug}", status_code=201)
def sample(slug: str, db: Session = db_dep, account=owner):
    if slug not in SAMPLES:
        raise HTTPException(404, "Sample not found.")
    name = slug + ".txt"
    existing = db.scalar(
        select(Document).where(
            Document.user_id == account.id,
            Document.sample.is_(True),
            Document.name == name,
        )
    )
    return (
        doc_meta(existing)
        if existing
        else store_doc(
            db, account, name, (SAMPLE_DIR / name).read_bytes(), True, SAMPLES[slug]
        )
    )


@app.get("/api/documents")
def documents(db: Session = db_dep, account=owner):
    return [
        doc_meta(d)
        for d in db.scalars(
            select(Document)
            .options(defer(Document.original))
            .where(Document.user_id == account.id)
            .order_by(Document.created_at.desc())
        )
    ]


@app.get("/api/documents/{key}")
def document(key: UUID, db: Session = db_dep, account=owner):
    doc = owned(db, Document, key, account)
    return {
        **doc_meta(doc),
        "segments": [
            dict(id=s.id, section=s.section, page=s.page, text=s.text)
            for s in segments(db, doc.id)
        ],
    }


@app.get("/api/documents/{key}/original")
def original(key: UUID, db: Session = db_dep, account=owner):
    doc = owned(db, Document, key, account)
    return Response(
        doc.original,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(doc.name, safe="")
        },
    )


@app.post("/api/presentations/generate-outline")
def outline(payload: Config, db: Session = db_dep, account=owner):
    doc = owned(db, Document, payload.document_id, account)
    items, engine = generate(
        "generate_outline", doc.sample, payload, segments(db, doc.id)
    )
    return {"outline": items, "engine": engine}


def verify_deck(db, deck, semantic=False):
    doc = db.get(Document, deck.document_id)
    sources = segments(db, doc.id)
    index = EvidenceIndex(sources)
    engine = provider(doc.sample)
    structural = (
        LABELS
        | {s.section for s in sources}
        | {f"{deck.purpose} · {deck.audience}", doc.title}
    )
    structural.update(chart[1] for s in sources if (chart := energy_chart(s)))
    rows = slides(db, deck)
    db.execute(delete(Claim).where(Claim.slide_id.in_([s.id for s in rows])))
    reviews_left = 2 if semantic and isinstance(engine, OpenAIProvider) else 0
    cache = {}
    for slide in rows:
        if chart := slide.data.get("chart"):
            slide.data = {
                **slide.data,
                "chart": Chart.model_validate(chart).model_dump(),
            }
        context = slide.data["title"] + "\n" + slide.data.get("subtitle", "")
        if not heading_locations(context) and heading_locations(deck.title):
            context = deck.title
        for text in slide_claims(slide.data, structural):
            key = (context, text)
            if key not in cache:
                result = index.check(text, context)
                if reviews_left and result.method == RELATED_PASSAGE:
                    reviews_left -= 1
                    try:
                        result = engine.review(text, result)
                    except ValueError:
                        pass
                cache[key] = result
            result = cache[key]
            claim = Claim(slide_id=slide.id, text=text)
            db.add(claim)
            db.flush()
            db.add(VerificationResult(claim_id=claim.id, **vars(result)))
    deck.verification_version = VERIFICATION_VERSION
    db.flush()


def evidence_rows(db, deck):
    if deck.verification_version < VERIFICATION_VERSION:
        # The conditional write serializes concurrent first reads and edits.
        won = db.execute(
            update(Presentation)
            .where(
                Presentation.id == deck.id,
                Presentation.verification_version < VERIFICATION_VERSION,
            )
            .values(verification_version=VERIFICATION_VERSION)
        )
        if won.rowcount:
            verify_deck(db, deck)
        db.commit()
        db.refresh(deck)
    query = (
        select(
            Slide.id,
            Slide.position,
            Claim.text,
            VerificationResult,
            DocumentSegment.section,
            DocumentSegment.page,
        )
        .select_from(Slide)
        .join(Claim)
        .join(VerificationResult)
        .outerjoin(DocumentSegment, VerificationResult.segment_id == DocumentSegment.id)
        .where(Slide.presentation_id == deck.id)
        .order_by(Slide.position, Claim.created_at)
    )
    return [
        dict(
            slide_id=sid,
            slide_number=pos + 1,
            claim=text,
            status=v.status,
            excerpt=v.excerpt,
            explanation=v.explanation,
            method=v.method,
            segment_id=v.segment_id,
            section=section,
            page=page,
        )
        for sid, pos, text, v, section, page in db.execute(query)
    ]


def deck_meta(deck):
    return {
        key: getattr(deck, key)
        for key in (
            "id",
            "document_id",
            "title",
            "theme",
            "audience",
            "purpose",
            "engine",
            "revision",
            "created_at",
            "updated_at",
        )
    }


def full_deck(db, deck):
    refs = defaultdict(list)
    evidence = evidence_rows(db, deck)
    for e in evidence:
        if e["status"] == "Supported" and e["section"] not in refs[e["slide_id"]]:
            refs[e["slide_id"]].append(e["section"])
    return {
        **deck_meta(deck),
        "document": doc_meta(db.get(Document, deck.document_id)),
        "verification": evidence,
        "slides": [
            dict(
                **s.data,
                id=s.id,
                slide_number=s.position + 1,
                source_references=refs[s.id],
            )
            for s in slides(db, deck)
        ],
    }


@app.post("/api/presentations/generate", status_code=201)
def create(payload: Generate, db: Session = db_dep, account=owner):
    doc = owned(db, Document, payload.document_id, account)
    parts = segments(db, doc.id)
    ids = {s.id for s in parts}
    if len(payload.outline) != payload.slide_count or any(
        str(sid) not in ids for o in payload.outline for sid in o.segment_ids
    ):
        raise HTTPException(
            422, "Outline length or source references do not match this document."
        )
    models, engine = generate(
        "generate_slides", doc.sample, payload, parts, payload.outline
    )
    deck = Presentation(
        document_id=doc.id,
        user_id=account.id,
        title=payload.title,
        theme=payload.theme,
        audience=payload.audience,
        purpose=payload.purpose,
        engine=engine,
    )
    db.add(deck)
    db.flush()
    db.add_all(
        Slide(presentation_id=deck.id, position=i, data=s.model_dump())
        for i, s in enumerate(models)
    )
    db.flush()
    verify_deck(db, deck)
    db.commit()
    return full_deck(db, deck)


@app.get("/api/presentations")
def presentations(db: Session = db_dep, account=owner):
    q = (
        select(Presentation, func.count(Slide.id))
        .join(Slide)
        .where(Presentation.user_id == account.id)
        .group_by(Presentation.id)
        .order_by(Presentation.updated_at.desc())
    )
    return [{**deck_meta(d), "slide_count": count} for d, count in db.execute(q)]


@app.get("/api/presentations/{key}")
def presentation(key: UUID, db: Session = db_dep, account=owner):
    return full_deck(db, owned(db, Presentation, key, account))


def reserve_revision(db, deck, expected):
    updated = db.execute(
        update(Presentation)
        .where(Presentation.id == deck.id, Presentation.revision == expected)
        .values(revision=expected + 1, updated_at=now())
    )
    if not updated.rowcount:
        raise HTTPException(409, "A newer version exists. Reload before editing.")


def finish_edit(db, deck):
    db.flush()
    verify_deck(db, deck)
    db.commit()
    return full_deck(db, deck)


@app.put("/api/presentations/{key}")
def save(key: UUID, payload: DeckEdit, db: Session = db_dep, account=owner):
    deck = owned(db, Presentation, key, account)
    reserve_revision(db, deck, payload.revision)
    existing = {s.id: s for s in slides(db, deck)}
    deck.title, deck.theme = payload.title, payload.theme
    for i, data in enumerate(payload.slides):
        if data.id:
            row = existing.pop(str(data.id), None)
            if row is None:
                raise HTTPException(422, "Invalid or duplicated slide identifier.")
        else:
            row = Slide(presentation_id=deck.id)
            db.add(row)
        row.data, row.position = data.model_dump(exclude={"id"}), i
    for row in existing.values():
        db.delete(row)
    return finish_edit(db, deck)


@app.post("/api/presentations/{key}/slides", status_code=201)
def add_slide(key: UUID, payload: SingleEdit, db: Session = db_dep, account=owner):
    deck = owned(db, Presentation, key, account)
    reserve_revision(db, deck, payload.revision)
    rows = slides(db, deck)
    if len(rows) >= 30:
        raise HTTPException(422, "Maximum of 30 slides.")
    db.add(
        Slide(
            presentation_id=deck.id, data=payload.slide.model_dump(), position=len(rows)
        )
    )
    return finish_edit(db, deck)


def slide_in(db, deck, sid):
    row = db.scalar(
        select(Slide).where(Slide.id == str(sid), Slide.presentation_id == deck.id)
    )
    if row is None:
        raise HTTPException(404, "Slide not found.")
    return row


@app.put("/api/presentations/{key}/slides/{sid}")
def edit_slide(
    key: UUID, sid: UUID, payload: SingleEdit, db: Session = db_dep, account=owner
):
    deck = owned(db, Presentation, key, account)
    reserve_revision(db, deck, payload.revision)
    slide_in(db, deck, sid).data = payload.slide.model_dump()
    return finish_edit(db, deck)


@app.delete("/api/presentations/{key}/slides/{sid}")
def remove_slide(
    key: UUID, sid: UUID, revision: int, db: Session = db_dep, account=owner
):
    deck = owned(db, Presentation, key, account)
    reserve_revision(db, deck, revision)
    row = slide_in(db, deck, sid)
    remaining = [s for s in slides(db, deck) if s.id != row.id]
    if not remaining:
        raise HTTPException(422, "Keep at least one slide.")
    db.delete(row)
    for i, slide in enumerate(remaining):
        slide.position = i
    return finish_edit(db, deck)


@app.post("/api/presentations/{key}/verify")
def verify(key: UUID, revision: int, db: Session = db_dep, account=owner):
    deck = owned(db, Presentation, key, account)
    reserve_revision(db, deck, revision)
    verify_deck(db, deck, semantic=True)
    db.commit()
    return full_deck(db, deck)


@app.get("/api/presentations/{key}/verification")
def verification(key: UUID, db: Session = db_dep, account=owner):
    return evidence_rows(db, owned(db, Presentation, key, account))


@app.post("/api/presentations/{key}/export")
def export(key: UUID, revision: int, db: Session = db_dep, account=owner):
    deck = owned(db, Presentation, key, account)
    if deck.revision != revision:
        raise HTTPException(409, "Reload the newest version before export.")
    data = full_deck(db, deck)
    # All edits and explicit reverifications increment revision in the same
    # transaction as their slide/claim writes. Read the scalar from the DB
    # after materializing every field, bypassing the session identity map.
    current = db.scalar(select(Presentation.revision).where(Presentation.id == deck.id))
    if current != revision or data["revision"] != revision:
        raise HTTPException(409, "Reload the newest version before export.")
    for s in data["slides"]:
        findings = [e for e in data["verification"] if e["slide_id"] == s["id"]]
        details = [
            f"{e['status']} · {e['claim']}"
            + (
                f"\n{data['document']['name']} · {e['section']}\n{e['excerpt']}"
                if e["excerpt"]
                else ""
            )
            for e in findings
        ]
        if details:
            s["notes"] = s["notes"] + "\n\nClaim evidence\n" + "\n\n".join(details)
    binary = export_pptx(data)
    db.add(ExportJob(presentation_id=deck.id, revision=revision, size=len(binary)))
    db.commit()
    name = re.sub(r"[^\w .-]", "", data["title"]).strip(" .") or "Presentation"
    return Response(
        binary,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(name + ".pptx")
        },
    )
