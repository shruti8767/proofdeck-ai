from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from threading import Event

import pytest
from fastapi.testclient import TestClient
from pptx import Presentation as PowerPoint
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from backend.app.database import Base, session_db
from backend.app.main import app, rate


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    engine = create_engine(
        "sqlite:///" + (tmp_path / "test.db").as_posix(),
        connect_args={"check_same_thread": False},
    )
    event.listen(
        engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON")
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)

    def database():
        with sessions() as db:
            yield db

    app.dependency_overrides[session_db] = database
    rate.clear()
    with TestClient(app, headers={"X-ProofDeck": "studio"}) as c:
        assert c.post("/api/session").is_success
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def make_deck(c, slug="energy", theme="Modern Dark", count=8):
    doc = c.post("/api/samples/" + slug).json()
    config = dict(
        document_id=doc["id"], title=doc["title"], theme=theme, slide_count=count
    )
    result = c.post("/api/presentations/generate-outline", json=config)
    assert result.is_success, result.text
    outline = result.json()["outline"]
    assert len(outline) == count
    outline[2]["title"] = "Opening findings"
    response = c.post(
        "/api/presentations/generate", json={**config, "outline": outline}
    )
    assert response.is_success, response.text
    return response.json()


@pytest.mark.parametrize(
    "slug,theme,count",
    [
        ("energy", "Modern Dark", 8),
        ("business", "Professional", 10),
        ("technology", "Minimal Light", 12),
    ],
)
def test_generate_and_export(client, slug, theme, count):
    deck = make_deck(client, slug, theme, count)
    assert len(deck["slides"]) == count and deck["theme"] == theme
    assert (
        deck["engine"] == "Deterministic demo"
        and deck["slides"][2]["title"] == "Opening findings"
    )
    assert any(
        e["status"] == "Supported" and e["segment_id"] for e in deck["verification"]
    )
    path = "/api/presentations/" + deck["id"]
    result = client.post(path + "/export?revision=1")
    assert result.status_code == 200
    ppt = PowerPoint(BytesIO(result.content))
    assert len(ppt.slides) == count
    assert ppt.slides[2].shapes.title.text == "Opening findings"
    assert client.get("/api/presentations").json()[0]["id"] == deck["id"]


def test_edit_reorder_isolation_and_stale_writes(client):
    deck = make_deck(client)
    url = "/api/presentations/" + deck["id"]
    selected = deck["slides"][3]
    data = {
        k: selected[k]
        for k in ("title", "layout", "content", "subtitle", "notes", "chart")
    }
    data["content"] = ["Wind supplied 99% of total electricity in 2025."]
    edited = client.put(
        url + "/slides/" + selected["id"], json={"slide": data, "revision": 1}
    ).json()
    assert any(e["status"] == "Conflicting" for e in edited["verification"])
    assert client.post(url + "/export?revision=1").status_code == 409
    rows = [{k: s[k] for k in (*data, "id")} for s in reversed(edited["slides"])]
    payload = dict(revision=2, title="Updated deck", theme="Professional", slides=rows)
    assert client.put(url, json=payload).json()["slides"][0]["id"] == rows[0]["id"]
    assert client.put(url, json=payload).status_code == 409
    added = client.post(url + "/slides", json={"slide": data, "revision": 3}).json()
    assert len(added["slides"]) == 9
    removed = client.delete(
        url + "/slides/" + added["slides"][-1]["id"] + "?revision=4"
    ).json()
    assert len(removed["slides"]) == 8
    assert client.post(url + "/verify?revision=5").json()["revision"] == 6
    client.cookies.clear()
    client.post("/api/session")
    assert client.get(url).status_code == 404
    assert (
        client.get("/api/documents/" + deck["document_id"] + "/original").status_code
        == 404
    )
    assert client.get("/api/presentations").json() == []


def test_export_overlapping_edit(client, monkeypatch):
    from backend.app import main
    from backend.app.database import ExportJob
    from sqlalchemy import select

    deck = make_deck(client)
    path = "/api/presentations/" + deck["id"]
    read_evidence, edit_finished = Event(), Event()
    original = main.evidence_rows

    def pause_once(db, presentation):
        rows = original(db, presentation)
        if not read_evidence.is_set():
            read_evidence.set()
            assert edit_finished.wait(15)
        return rows

    monkeypatch.setattr(main, "evidence_rows", pause_once)
    slide = deck["slides"][0]
    with ThreadPoolExecutor(max_workers=1) as pool:
        exporting = pool.submit(client.post, path + "/export?revision=1")
        try:
            assert read_evidence.wait(15)
            edit = client.put(
                path + "/slides/" + slide["id"],
                json={
                    "revision": 1,
                    "slide": {
                        "title": "Updated while exporting",
                        "content": ["Revised finding."],
                    },
                },
            )
            assert edit.status_code == 200
        finally:
            edit_finished.set()
        assert exporting.result(timeout=15).status_code == 409

    db_session = app.dependency_overrides.get(session_db, session_db)
    with contextmanager(db_session)() as db:
        assert not db.scalar(
            select(ExportJob.id).where(ExportJob.presentation_id == deck["id"])
        )
    response = client.post(path + "/export?revision=2")
    assert response.status_code == 200
    first_slide = PowerPoint(BytesIO(response.content)).slides[0]
    assert first_slide.shapes.title.text == "Updated while exporting"
    assert "Revised finding." in first_slide.notes_slide.notes_text_frame.text


def test_long_structural_lists_are_labeled_on_slide_and_in_export(client):
    deck = make_deck(client, count=12)
    response = client.post("/api/presentations/" + deck["id"] + "/export?revision=1")
    ppt = PowerPoint(BytesIO(response.content))
    for index, label in [(1, "Selected topics"), (-1, "Selected source sections")]:
        assert len(deck["slides"][index]["content"]) == 6
        assert deck["slides"][index]["subtitle"] == label
        assert any(
            s.has_text_frame and s.text == label for s in ppt.slides[index].shapes
        )


def test_upload_and_request_limits(client):
    assert (
        client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"Operations\nSolar generation grew.")},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/documents/upload", files={"file": ("notes.pdf", b"Not a PDF")}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"a" * (8 * 1024**2 + 1))},
        ).status_code
        == 413
    )
    assert (
        client.post("/api/presentations/generate-outline", json={}).status_code == 422
    )
    assert client.post("/api/session", headers={"X-ProofDeck": ""}).status_code == 403


def test_rate_limit_preserves_existing_buckets_at_capacity(client, monkeypatch):
    from backend.app import main

    monkeypatch.setattr(main, "MAX_RATE_BUCKETS", 1)
    # The fixture already allocated a session-creation bucket.
    result = client.post("/api/samples/energy")
    assert result.status_code == 429
    assert result.headers["retry-after"] == "60"
    assert len(main.rate) == 1
    assert client.post("/api/session").status_code == 200


def test_slide_scope_cache_and_legacy_evidence_refresh(client):
    from sqlalchemy import update
    from backend.app.database import Presentation, VerificationResult

    fact = "Production reached 46 GWh in 2025."
    source = f"North region\n{fact}\n\nSouth region\nProduction is monitored monthly."
    doc = client.post(
        "/api/documents/upload", files={"file": ("regions.txt", source.encode())}
    ).json()
    config = dict(document_id=doc["id"], title="Annual review", slide_count=8)
    outline = client.post("/api/presentations/generate-outline", json=config).json()[
        "outline"
    ]
    deck = client.post(
        "/api/presentations/generate", json={**config, "outline": outline}
    ).json()
    path = "/api/presentations/" + deck["id"]
    edits = [
        {"title": scope, "layout": "bullets", "content": [fact]}
        for scope in ["North region", "South region"]
    ]
    response = client.put(
        path,
        json={
            "revision": 1,
            "title": "Annual review",
            "theme": "Professional",
            "slides": edits,
        },
    )
    assert response.status_code == 200
    north_id = next(
        s["id"]
        for s in client.get("/api/documents/" + doc["id"]).json()["segments"]
        if s["section"] == "North region"
    )

    def check(rows):
        assert [
            (e["slide_number"], e["status"], e["segment_id"])
            for e in rows
            if e["claim"] == fact
        ] == [(1, "Supported", north_id), (2, "Needs Review", north_id)]

    check(response.json()["verification"])
    # Simulate evidence already stored by 0001, before the new engine existed.
    with contextmanager(app.dependency_overrides[session_db])() as db:
        db.execute(update(Presentation).values(verification_version=0))
        db.execute(update(VerificationResult).values(status="Supported"))
        db.commit()
    check(client.get(path + "/verification").json())
    reopened = client.get(path).json()
    check(reopened["verification"])
    assert reopened["slides"][1]["source_references"] == []
    file = client.post(path + "/export?revision=2")
    ppt = PowerPoint(BytesIO(file.content))
    assert "Needs Review" in ppt.slides[1].notes_slide.notes_text_frame.text
    # A generic slide in a region-specific presentation inherits the deck scope.
    updated = client.put(
        path,
        json={
            "revision": 2,
            "title": "South region",
            "theme": "Professional",
            "slides": [{"title": "Summary", "layout": "bullets", "content": [fact]}],
        },
    )
    assert updated.status_code == 200
    item = next(e for e in updated.json()["verification"] if e["claim"] == fact)
    assert (item["status"], item["segment_id"]) == ("Needs Review", north_id)
