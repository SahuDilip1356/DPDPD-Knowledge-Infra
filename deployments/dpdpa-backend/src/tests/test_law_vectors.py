"""Search by meaning inside this service: the law's saved vectors, with no vector database."""

import os
from types import SimpleNamespace

import pytest

from src.reasoning import law_vectors
from src.reasoning import reasoning_engine as re_mod
from src.reasoning.model_client import MockModelClient, ModelClient
from src.reasoning.reasoning_engine import GroundedReasoningEngine
from src.schemas.corpus_contract import PROVISIONS_PATH, load_law
from src.storage.db_client import DatabaseClient
from src.tests.test_full_provision_text import FakeSupabase, stored_row

pytestmark = pytest.mark.skipif(not os.path.exists(PROVISIONS_PATH),
                                reason="the law file ships outside this package")
LAW = load_law() if os.path.exists(PROVISIONS_PATH) else {}
MODEL = "text-embedding-3-small"
HINGLISH = "mera data delete karwana hai kaise kare"  # no lane that reads words finds anything


@pytest.fixture(autouse=True)
def no_pinecone(monkeypatch):
    for name in ("PINECONE_API_KEY", "OFFLINE_MODE"):
        monkeypatch.delenv(name, raising=False)


def engine_with(client, rows=None):
    db = DatabaseClient("sqlite:///:memory:")
    db.supabase = None
    for row in rows or [stored_row(label) for label in ("S6", "S8", "S12", "S33")]:
        db.publish_ko(row)
    return GroundedReasoningEngine(db_client=db, model_client=client)


def client_near(label, model=MODEL):
    """A client whose question vector is the vector of one provision."""
    vector = law_vectors.load().vector(LAW[label]["urn"], LAW[label]["text"])
    return SimpleNamespace(embed_model=model, embed=lambda _q: vector)


def found(engine, question=HINGLISH):
    return [ko["urn"] for ko in engine.retrieve_context(question)]


def test_every_provision_has_a_vector_of_its_current_text():
    saved = law_vectors.load()
    assert [label for label, p in LAW.items() if saved.vector(p["urn"], p["text"]) is None] == []
    assert len(saved) == len(LAW)


def test_a_question_that_shares_no_words_finds_the_law_by_meaning():
    assert found(engine_with(SimpleNamespace())) == []
    engine = engine_with(client_near("S12"))
    assert found(engine)[0] == LAW["S12"]["urn"]
    assert "vector" in engine.retrieve_context(HINGLISH)[0]["match"]


def test_a_title_may_differ_but_changed_law_is_never_matched_by_an_old_vector(capsys):
    retitled = {**stored_row("S12"), "title": "Another title"}
    assert found(engine_with(client_near("S12"), [retitled])) == [LAW["S12"]["urn"]]
    amended = stored_row("S12")
    amended["body"]["full_text"] += " Amended."
    assert found(engine_with(client_near("S12"), [amended])) == []
    assert LAW["S12"]["urn"] in capsys.readouterr().out


def test_weak_matches_are_dropped():
    vector = law_vectors.load().vector(LAW["S12"]["urn"], LAW["S12"]["text"])
    opposite = SimpleNamespace(embed_model=MODEL, embed=lambda _q: [-x for x in vector])
    assert found(engine_with(opposite)) == []


@pytest.mark.parametrize("model", ["text-embedding-004", "text-embedding-3-large", None])
def test_vectors_from_another_model_are_never_compared(model):
    engine = engine_with(client_near("S12", model))
    assert not engine.searches_by_meaning
    assert found(engine) == []


def test_a_failed_embedding_is_an_outage_only_when_no_other_lane_finds_law(capsys):
    def fail(_q):
        raise RuntimeError("https://api.example/?key=SECRET")
    engine = engine_with(SimpleNamespace(embed_model=MODEL, embed=fail))
    with pytest.raises(re_mod.StoreUnavailable):
        engine.retrieve_context(HINGLISH)
    assert found(engine, "What does Section 8 say?")[0] == LAW["S8"]["urn"]
    assert "SECRET" not in capsys.readouterr().out


def test_pinecone_is_used_instead_when_it_is_configured(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "k")
    engine = engine_with(client_near("S12"))
    engine._query_pinecone_vectors = lambda _q: [LAW["S33"]["urn"]]
    assert found(engine) == [LAW["S33"]["urn"]]


def test_the_client_names_the_model_it_embeds_with(monkeypatch):
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "EMBED_MODEL", "OPENAI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert ModelClient().embed_model is None
    assert MockModelClient().embed_model is None
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    assert ModelClient().embed_model == MODEL
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    assert ModelClient().embed_model == MODEL
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert ModelClient().embed_model == "text-embedding-004"


def test_readiness_says_whether_ask_searches_by_meaning(monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import api_service
    client = TestClient(api_service.app)
    monkeypatch.setattr(api_service.reasoning_engine, "model_client", client_near("S12"))
    assert client.get("/health/ready").json()["meaning_search"] is True
    monkeypatch.setattr(api_service.reasoning_engine, "model_client", client_near("S12", "other"))
    assert client.get("/health/ready").json()["meaning_search"] is False


def test_law_read_from_supabase_is_searched_by_meaning_too():
    engine = GroundedReasoningEngine(db_client=SimpleNamespace(supabase=FakeSupabase([stored_row("S12")])),
                                     model_client=client_near("S12"))
    assert found(engine) == [LAW["S12"]["urn"]]


@pytest.mark.parametrize("bad", [[float("nan")] * 1536, [float("inf")] * 1536, [0.0] * 1536, [0.1] * 768, []])
def test_an_unusable_question_vector_is_an_outage_not_an_empty_result(bad):
    engine = engine_with(SimpleNamespace(embed_model=MODEL, embed=lambda _q: bad))
    with pytest.raises(re_mod.StoreUnavailable):
        engine.retrieve_context(HINGLISH)


def test_the_length_of_a_question_vector_does_not_change_the_match():
    vector = law_vectors.load().vector(LAW["S12"]["urn"], LAW["S12"]["text"])
    short = SimpleNamespace(embed_model=MODEL, embed=lambda _q: [x / 10 for x in vector])
    assert found(engine_with(short)) == found(engine_with(client_near("S12"))) != []


def test_offline_mode_sends_nothing(monkeypatch):
    monkeypatch.setenv("OFFLINE_MODE", "1")

    def sent(_q):
        raise AssertionError("a question was sent")
    engine = engine_with(SimpleNamespace(embed_model=MODEL, embed=sent))
    assert found(engine) == [] and not engine.searches_by_meaning


def test_a_blank_pinecone_key_does_not_switch_the_lane_off(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "  ")
    assert found(engine_with(client_near("S12")))[0] == LAW["S12"]["urn"]


def test_readiness_counts_the_provisions_that_have_a_vector(monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import api_service
    amended = stored_row("S12")
    amended["body"]["full_text"] += " "
    engine = engine_with(client_near("S8"), [stored_row("S8"), amended])
    monkeypatch.setattr(api_service, "reasoning_engine", engine)
    ready = lambda: TestClient(api_service.app).get("/health/ready").json()["law_with_vectors"]  # noqa: E731
    assert ready() is None  # no question yet, so the law has not been read
    engine.retrieve_context(HINGLISH)
    assert ready() == "1 of 2"
