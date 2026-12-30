"""Tests for the real-corpus eval. Run: python -m pytest -q evals/test_real_corpus.py"""

import json
import re
import socket

import pytest

import evals.runner  # noqa: F401  puts the deployed backend first on sys.path
from evals import embeddings, real_corpus
from evals.scorers import nonexistent_provisions, provision_mentions
from src.reasoning import law_vectors
from src.reasoning.model_client import ModelClient

VALID = ({f"S{n}" for n in range(1, 45)} | {f"R{n}" for n in range(1, 24)} | {"ACT-SCHEDULE"}
         | {f"SCH-{o}" for o in "FIRST SECOND THIRD FOURTH FIFTH SIXTH SEVENTH".split()})


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """No network, no Pinecone, and reports go to a temporary directory."""
    def refuse(self, address):
        raise RuntimeError(f"network call during an eval test: {address}")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    for key in ("PINECONE_API_KEY", "OFFLINE_MODE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(real_corpus, "REPORTS_DIR", str(tmp_path))
    return tmp_path


def report(tmp_path):
    [path] = tmp_path.glob("real_corpus_*.json")
    return json.loads(path.read_text())


@pytest.mark.parametrize("text, labels", [
    ("Under Section 33(2) and the Schedule", ["S33"]),
    ("Sections 6 and 7 apply; see Rule 7(1)(a).", ["S6", "S7", "R7"]),
    ("the DPDP Rules 2025 and the Rules, 2025", []),
    ("Section 43A of the Information Technology Act, omitted by Section 44", ["S44"]),
    ("section 8 of the Act and Rule 3 of the DPDP Rules", ["S8", "R3"]),
    ("[urn:x (Page 1, Section Section 33, Hash: aa)] and Section None", ["S33"]),
    ("the Seventh Schedule and the Eighth Schedule", ["SCH-SEVENTH", "SCH-EIGHTH"]),
])
def test_provision_mentions(text, labels):
    assert [m["label"] for m in provision_mentions(text)] == labels


def test_nonexistent_provisions():
    assert nonexistent_provisions({"S33"}, "Section 45, Rule 24 and the Eighth Schedule", VALID) == [
        "R24", "S45", "SCH-EIGHTH"]
    assert nonexistent_provisions({"S33", "R7"}, "Section 33(2) and Rule 7", VALID) == []


def test_golden_labels_exist():
    for case in real_corpus.load_golden(real_corpus.GOLDEN_PATH):
        assert set(case.get("expect_provisions", [])) <= VALID, case["id"]
        assert case["expect_sufficient"] == (case["kind"] == "answer"), case["id"]


def test_offline_run_holds_invariants_without_network(isolated):
    assert real_corpus.run_real_corpus_suite(limit=4) == 0
    summary = report(isolated)["summary"]
    assert summary["cited_subset_retrieved"] == 1.0
    assert summary["no_nonexistent_provision"] == 1.0


class FakeLive(ModelClient):
    """Poses as a configured Gemini client; answers with a provision that does not exist."""
    calls = 0

    def __init__(self):
        super().__init__()
        self.gpt_oss_enabled, self.gemini_key = False, "fake"

    def generate_json(self, prompt):
        FakeLive.calls += 1
        urn = re.search(r"CITE AS: \[(\S+)\]", prompt).group(1)
        return {"answer": f"Section 99 applies [{urn}].", "cited_urns": [urn],
                "sufficient_evidence": True}


def test_cost_guard_stops_before_the_call(monkeypatch):
    monkeypatch.setattr(real_corpus, "ModelClient", FakeLive)
    FakeLive.calls = 0
    assert real_corpus.run_real_corpus_suite(live=True, limit=1, max_cost_usd=0.001) == 3
    assert FakeLive.calls == 0


def test_live_run_reports_cost_and_catches_invented_law(monkeypatch, isolated):
    monkeypatch.setattr(real_corpus, "ModelClient", FakeLive)
    assert real_corpus.run_real_corpus_suite(live=True, limit=1, max_cost_usd=5.0) == 1
    result = report(isolated)
    assert result["cost"]["usd"] > 0 and result["cost"]["calls"] == 1
    assert result["results"][0]["details"]["nonexistent_provisions"] == ["S99"]


class DownLive(FakeLive):
    """A configured client whose provider is down (e.g. 429 credit exhausted)."""

    def generate_json(self, prompt):
        FakeLive.calls += 1
        raise real_corpus.ModelUnavailable("OpenRouter returned HTTP 429")


class FlakyLive(FakeLive):
    """Down for the first call only, then a valid refusal."""

    def generate_json(self, prompt):
        FakeLive.calls += 1
        if FakeLive.calls == 1:
            raise real_corpus.ModelUnavailable("OpenRouter returned HTTP 503")
        return {"answer": "INSUFFICIENT_EVIDENCE: not covered.", "cited_urns": [],
                "sufficient_evidence": False}


def test_outage_is_not_scored_as_refusal_and_stops_after_a_streak(monkeypatch, isolated):
    monkeypatch.setattr(real_corpus, "ModelClient", DownLive)
    FakeLive.calls = 0
    assert real_corpus.run_real_corpus_suite(live=True, limit=6, max_cost_usd=5.0) == 3
    assert FakeLive.calls == real_corpus.MAX_OUTAGE_STREAK
    assert not list(isolated.glob("real_corpus_*.json"))  # nothing measured, nothing reported


def test_partial_outage_is_counted_and_fails_the_gate(monkeypatch, isolated):
    monkeypatch.setattr(real_corpus, "ModelClient", FlakyLive)
    FakeLive.calls = 0
    assert real_corpus.run_real_corpus_suite(live=True, limit=3, max_cost_usd=5.0) == 1
    result = report(isolated)
    assert result["summary"]["model_unavailable"] == 1 and result["summary"]["runs"] == 2
    assert any("not measured" in f for f in result["gate_failures"])


# ---------------------------------------------------------------- T4: the retrieval gate (AC4, E4)

GOOD = {"cited_subset_retrieved": 1.0, "no_nonexistent_provision": 1.0, "only_primary_returned": 1.0,
        "expected_in_retrieved": 0.86, "refused_when_unsupported": 0.0}


def test_ac4_the_gate_passes_only_at_or_above_the_floor():
    assert real_corpus.check_gates(GOOD, None, 0.85) == []
    [failure] = real_corpus.check_gates({**GOOD, "expected_in_retrieved": 0.849}, None, 0.85)
    assert "expected_in_retrieved" in failure
    assert real_corpus.check_gates({**GOOD, "expected_in_retrieved": None}, None, 0.85)


def test_ac4_anything_but_primary_law_fails_the_run():
    [failure] = real_corpus.check_gates({**GOOD, "only_primary_returned": 0.98}, None)
    assert "only_primary_returned" in failure


def test_live_refusals_have_their_own_floor():
    assert real_corpus.check_gates(GOOD, None, 0.85, 0.5)
    assert real_corpus.check_gates({**GOOD, "refused_when_unsupported": 0.5}, None, 0.85, 0.5) == []


def test_ac4_a_run_below_the_floor_exits_non_zero_and_writes_no_baseline(monkeypatch, tmp_path):
    monkeypatch.setattr(real_corpus, "BASELINE_PATH", str(tmp_path / "baseline.json"))
    assert real_corpus.run_real_corpus_suite(limit=3, min_expected=1.01, write_baseline=True) == 1
    assert real_corpus.run_real_corpus_suite(limit=3, write_baseline=True) == 0
    assert not (tmp_path / "baseline.json").exists()


def test_saved_embeddings_cover_every_question():
    assert {embeddings.key(q) for q in embeddings.questions()} == set(embeddings.load()["vectors"])


def test_the_shipped_vectors_cover_every_provision_as_it_reads_now():
    shipped = law_vectors.load()
    law = real_corpus.law_objects()
    assert [ko["urn"] for ko in law if shipped.vector(ko["urn"], ko["body"]["full_text"]) is None] == []
    assert len(shipped) == len(law)


def test_retrieval_misses_the_floor_without_search_by_meaning(monkeypatch):
    """The floor is only worth something if losing the lane fails it, as it would live."""
    monkeypatch.setattr(real_corpus.RecordingEngine, "_query_vectors", lambda self, _q, _index: [])
    assert real_corpus.run_real_corpus_suite(min_expected=0.85) == 1


def test_a_changed_text_stops_the_run_instead_of_scoring_stale_vectors():
    with pytest.raises(KeyError, match="no saved embedding"):
        embeddings.SavedQuestions().vector("a question nobody embedded")


def test_packing_keeps_the_direction_of_a_vector():
    assert embeddings.unpack(embeddings.pack([3.0, 4.0])) == pytest.approx([0.6, 0.8])


def test_a_partial_run_cannot_pass_the_retrieval_floor():
    assert real_corpus.run_real_corpus_suite(limit=1, min_expected=0.0) == 1


def test_a_baseline_is_never_written_with_the_answers_left_in(monkeypatch, tmp_path):
    monkeypatch.setattr(real_corpus, "BASELINE_PATH", str(tmp_path / "baseline.json"))
    real_corpus.run_real_corpus_suite(holdout=False, min_expected=0.0, write_baseline=True)
    assert not (tmp_path / "baseline.json").exists()


@pytest.mark.parametrize("how", ["no_holdout", "other_dataset"])
def test_only_the_whole_golden_set_with_answers_held_out_passes_the_floor(how, monkeypatch, tmp_path):
    monkeypatch.setattr(real_corpus, "BASELINE_PATH", str(tmp_path / "baseline.json"))
    one = tmp_path / "one.jsonl"
    one.write_text(json.dumps(real_corpus.load_golden(real_corpus.GOLDEN_PATH)[0]) + "\n")
    args = {"holdout": False} if how == "no_holdout" else {"golden_path": str(one)}
    assert real_corpus.run_real_corpus_suite(min_expected=0.0, write_baseline=True, **args) == 1
    assert not (tmp_path / "baseline.json").exists()


def test_a_retrieval_outage_is_not_scored_as_a_refusal(monkeypatch, isolated):
    monkeypatch.setattr(real_corpus, "ModelClient", FakeLive)

    def down(self, _query):
        raise real_corpus.StoreUnavailable("vector search failed")
    monkeypatch.setattr(real_corpus.RecordingEngine, "retrieve_context", down)
    assert real_corpus.run_real_corpus_suite(live=True, limit=6, max_cost_usd=5.0) == 3
    assert not list(isolated.glob("real_corpus_*.json"))


def test_a_run_that_falls_below_the_baseline_never_replaces_it(monkeypatch, tmp_path):
    with open(real_corpus.BASELINE_PATH) as f:
        better = json.load(f)
    better["summary"]["provision_recall_mean"] = 0.99
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps(better))
    monkeypatch.setattr(real_corpus, "BASELINE_PATH", str(path))
    assert real_corpus.run_real_corpus_suite(
        min_expected=0.85, baseline_path=str(path), write_baseline=True) == 1
    assert json.loads(path.read_text()) == better


def test_a_passing_run_writes_the_baseline(monkeypatch, tmp_path):
    path = tmp_path / "baseline.json"
    monkeypatch.setattr(real_corpus, "BASELINE_PATH", str(path))
    assert real_corpus.run_real_corpus_suite(min_expected=0.85, write_baseline=True) == 0
    assert json.loads(path.read_text())["summary"]["expected_in_retrieved"] >= 0.85


@pytest.mark.parametrize("name", ["OPENAI_API_KEY", "OPENROUTER_API_KEY"])
def test_a_live_run_searches_by_meaning_as_the_service_would(name, monkeypatch):
    for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY", "EMBED_MODEL"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv(name, "k")
    metered = real_corpus.MeteredModelClient(ModelClient(), 1.0)
    assert metered.price_embed > 0
    assert real_corpus.RecordingEngine(model_client=metered).searches_by_meaning
