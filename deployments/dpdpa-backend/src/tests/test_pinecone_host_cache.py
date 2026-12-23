"""T3 (spec dpdpa-wiki-platform, AC2, E2): the Pinecone host is looked up once, and only a success is kept."""

import pytest

from src.reasoning import reasoning_engine as re_mod
from src.reasoning.reasoning_engine import GroundedReasoningEngine


class _Embedder:
    def embed(self, text):
        return [0.0, 0.1]


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


@pytest.fixture
def calls(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "test-key")
    monkeypatch.delenv("OFFLINE_MODE", raising=False)
    re_mod._reset_pinecone_host_cache()
    seen = {"get": 0, "post": 0, "fail_next_get": False}

    def fake_get(url, headers=None, timeout=None):
        seen["get"] += 1
        if seen.pop("fail_next_get", False):
            seen["fail_next_get"] = False
            return _Resp(500, {})
        return _Resp(200, {"host": "idx.example.pinecone.io"})

    def fake_post(url, headers=None, json=None, timeout=None):
        seen["post"] += 1
        assert url == "https://idx.example.pinecone.io/query"
        return _Resp(200, {"matches": [{"id": "urn:ki:in:dpdp:act:2023:s8", "score": 0.9}]})

    monkeypatch.setattr(re_mod.requests, "get", fake_get)
    monkeypatch.setattr(re_mod.requests, "post", fake_post)
    yield seen
    re_mod._reset_pinecone_host_cache()


def test_two_queries_make_one_host_lookup(calls):
    engine = GroundedReasoningEngine(model_client=_Embedder())
    assert engine._query_pinecone_vectors("breach") == ["urn:ki:in:dpdp:act:2023:s8"]
    assert engine._query_pinecone_vectors("consent") == ["urn:ki:in:dpdp:act:2023:s8"]
    assert calls["get"] == 1
    assert calls["post"] == 2


def test_a_failed_lookup_is_not_cached(calls):
    calls["fail_next_get"] = True
    engine = GroundedReasoningEngine(model_client=_Embedder())
    assert engine._query_pinecone_vectors("breach") is None
    assert engine._query_pinecone_vectors("breach") == ["urn:ki:in:dpdp:act:2023:s8"]
    assert calls["get"] == 2
    engine._query_pinecone_vectors("consent")
    assert calls["get"] == 2


def test_a_failed_query_drops_the_cached_host(calls, monkeypatch):
    engine = GroundedReasoningEngine(model_client=_Embedder())
    engine._query_pinecone_vectors("breach")
    assert calls["get"] == 1

    def failing_post(url, headers=None, json=None, timeout=None):
        return _Resp(503, {})

    monkeypatch.setattr(re_mod.requests, "post", failing_post)
    assert engine._query_pinecone_vectors("breach") is None
    assert "dpdpa-knowledge" not in re_mod._PINECONE_HOSTS
