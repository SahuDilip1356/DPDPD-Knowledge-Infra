"""Security, rate-limit, readiness, and provider-routing tests."""

from fastapi.testclient import TestClient

from src.api.api_service import app, db_client, model_client, query_rate_limiter
from src.reasoning.model_client import ModelClient


client = TestClient(app)


def test_admin_routes_fail_closed_without_configuration(monkeypatch):
    monkeypatch.delenv("ADMIN_API_KEY", raising=False)
    for path in ("/admin/stats", "/admin/search-audit", "/admin/ingestion-audit"):
        assert client.get(path).status_code == 503


def test_admin_routes_require_correct_key(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")
    for path in ("/admin/stats", "/admin/search-audit", "/admin/ingestion-audit"):
        assert client.get(path).status_code == 401
        assert client.get(
            path, headers={"X-Admin-Key": "wrong-key"}
        ).status_code == 401
        assert client.get(
            path, headers={"X-Admin-Key": "correct-key"}
        ).status_code == 200


def test_empty_stats_are_truthful(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")

    class EmptyQuery:
        def filter(self, *_args):
            return self

        def all(self):
            return []

    class EmptySession:
        def query(self, *_args):
            return EmptyQuery()

        def close(self):
            pass

    monkeypatch.setattr(db_client, "Session", EmptySession)
    response = client.get(
        "/admin/stats", headers={"X-Admin-Key": "correct-key"}
    )
    assert response.json() == {
        "total_knowledge_objects": 0,
        "core_layer_count": 0,
        "opinion_layer_count": 0,
        "other_layers_count": 0,
    }


def test_query_payload_limit_rejects_before_model():
    response = client.post("/knowledge/query", json={"query": "x" * 4001})
    assert response.status_code == 422


def test_query_rate_limit_returns_retry_after(monkeypatch):
    query_rate_limiter.reset()
    monkeypatch.setenv("QUERY_RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setenv("QUERY_RATE_LIMIT_PER_DAY", "100")
    assert client.post("/knowledge/query", json={"query": "one"}).status_code == 200
    assert client.post("/knowledge/query", json={"query": "two"}).status_code == 200
    limited = client.post("/knowledge/query", json={"query": "three"})
    assert limited.status_code == 429
    assert "retry-after" in limited.headers
    query_rate_limiter.reset()


def test_production_readiness_fails_without_model_key(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(model_client, "gemini_key", None)
    monkeypatch.setattr(model_client, "oai_key", None)
    monkeypatch.setattr(model_client, "gpt_oss_enabled", False)
    assert client.get("/health/ready").status_code == 503


def test_gpt_oss_is_preferred_cook(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("GPT_OSS_MODEL", "gpt-oss:20b")
    monkeypatch.setenv("GPT_OSS_BASE_URL", "http://127.0.0.1:11434/v1")
    model = ModelClient()
    assert model.gpt_oss_enabled is True
    assert model.is_configured is True
    monkeypatch.setattr(model, "_generate_gpt_oss", lambda _prompt: "oss-cooked")
    assert model.generate("prompt") == "oss-cooked"


def test_openrouter_is_used_for_generation_and_vision(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GPT_OSS_BASE_URL", raising=False)
    monkeypatch.delenv("GPT_OSS_MODEL", raising=False)
    monkeypatch.delenv("GPT_OSS_API_KEY", raising=False)
    monkeypatch.delenv("REASONING_PROVIDER", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "router-key")
    model = ModelClient()
    assert model.oai_provider == "OpenRouter"
    assert model.is_configured is True

    monkeypatch.setattr(model, "_generate_openai", lambda _prompt: "generated")
    monkeypatch.setattr(
        model,
        "_generate_vision_openai",
        lambda _prompt, _mime, _bytes: "vision",
    )
    assert model.generate("prompt") == "generated"
    assert model.generate_vision("prompt", "image/png", b"bytes") == "vision"


def test_an_oversized_body_is_refused_whether_or_not_it_states_its_size(monkeypatch):
    monkeypatch.setenv("DISABLE_RATE_LIMITS", "1")
    big = b'{"query": "' + b"x" * 200_000 + b'"}'
    headers = {"Content-Type": "application/json", "Origin": "https://dpdpa.wiki"}
    stated = client.post("/knowledge/query", content=big, headers=headers)
    streamed = client.post("/knowledge/query", content=iter([big[:100_000], big[100_000:]]), headers=headers)
    for response in (stated, streamed):
        assert response.status_code == 413
        assert response.headers["access-control-allow-origin"] == "https://dpdpa.wiki"


def test_reading_stops_at_the_body_limit():
    import asyncio
    from src.api.api_service import MAX_BODY_BYTES, BodySizeLimit
    pulled = 0

    async def receive():
        nonlocal pulled
        pulled += 1
        return {"type": "http.request", "body": b"x" * 10_000, "more_body": True}

    sent = []

    async def send(message):
        sent.append(message)

    async def never(*_args):
        raise AssertionError("the app must not see an oversized body")

    asyncio.run(BodySizeLimit(never)({"type": "http", "headers": []}, receive, send))
    assert sent[0]["status"] == 413
    assert pulled <= MAX_BODY_BYTES // 10_000 + 1


def test_the_unlimited_text_diff_is_gone():
    assert client.get("/api/v1/diff?source_a=a&source_b=b").status_code == 404


def test_the_limiter_forgets_an_address_after_a_day(monkeypatch):
    from src.api import api_service
    limiter = api_service.SlidingWindowRateLimiter()
    clock = [1000.0]
    monkeypatch.setattr(api_service.time, "monotonic", lambda: clock[0])
    limiter.enforce("query-day", "192.0.2.1", 100, 86_400)
    clock[0] += 86_000
    limiter.enforce("query-day", "192.0.2.2", 100, 86_400)
    limiter.forget_idle()
    assert len(limiter._events) == 2
    clock[0] += 500
    limiter.forget_idle()
    assert [key[1] for key in limiter._events] == ["192.0.2.2"]


def test_a_non_ascii_admin_key_is_refused_not_an_error(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "correct-key")
    response = client.get("/admin/stats", headers={b"X-Admin-Key": b"caf\xe9"})
    assert response.status_code == 401
