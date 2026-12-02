from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from backend.app.generation import DemoProvider, OpenAIProvider, generate, provider
from backend.app.schemas import Config


@pytest.mark.parametrize(
    "body,status",
    [
        (b"not json", 200),
        (b"null", 200),
        (b"[]", 200),
        (b'{"choices":[]}', 200),
        (b'{"choices":null}', 200),
        (b'{"choices":[null]}', 200),
        (b'{"choices":[{"message":null}]}', 200),
        (b'{"choices":[{"message":{"content":{}}}]}', 200),
        (b'{"choices":[{"message":{"content":"{}"}}]}', 200),
        (b'{"error":"provider unavailable"}', 429),
        (b"unavailable", 503),
    ],
)
def test_malformed_completion_falls_back(monkeypatch, body, status):
    calls = []

    def respond(url, **kwargs):
        calls.append(1)
        return httpx.Response(status, content=body, request=httpx.Request("POST", url))

    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(httpx, "post", respond)
    config, segments = sample_input()
    outline = DemoProvider().generate_outline(config, segments)
    slides, engine = generate("generate_slides", False, config, segments, outline)
    assert len(calls) == 2
    assert engine == "Deterministic demo (fallback)"
    assert [s.title for s in slides] == [item.title for item in outline]


def sample_input():
    seg = SimpleNamespace(
        id=str(uuid4()), section="Production", text="Output reached 42 GWh in 2025."
    )
    return Config(document_id=uuid4(), title="Operations"), [seg]


def test_samples_force_local_generation(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    assert type(provider(True)) is DemoProvider
    assert type(provider(False)) is OpenAIProvider


def test_valid_completion_envelope_accepts_provider_metadata(monkeypatch):
    import json

    config, parts = sample_input()
    expected = DemoProvider().generate_outline(config, parts)
    content = json.dumps(
        {"outline": [item.model_dump(mode="json") for item in expected]}
    )

    def respond(url, **kwargs):
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "id": "fixture",
                "choices": [
                    {"message": {"role": "assistant", "content": content}, "index": 0}
                ],
            },
        )

    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(httpx, "post", respond)
    result, label = generate("generate_outline", False, config, parts)
    assert label == "OpenAI"
    assert result == expected


def test_timeout_retries_once_then_falls_back(monkeypatch):
    calls = []

    def timeout(*args, **kwargs):
        calls.append(1)
        raise httpx.ReadTimeout("simulated")

    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(httpx, "post", timeout)
    config, parts = sample_input()
    rows, label = generate("generate_outline", False, config, parts)
    assert len(calls) == 2 and len(rows) == 8
    assert label == "Deterministic demo (fallback)"


def test_foreign_model_references_rejected(monkeypatch):
    from backend.app.generation import OutlineResponse
    from backend.app.schemas import OutlineItem

    config, parts = sample_input()
    bad = OutlineResponse(
        outline=[
            OutlineItem(title="Source", layout="bullets", segment_ids=[uuid4()])
            for _ in range(8)
        ]
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(OpenAIProvider, "request", lambda *args: bad)
    rows, label = generate("generate_outline", False, config, parts)
    assert "fallback" in label
    assert all(str(sid) == parts[0].id for row in rows for sid in row.segment_ids)
