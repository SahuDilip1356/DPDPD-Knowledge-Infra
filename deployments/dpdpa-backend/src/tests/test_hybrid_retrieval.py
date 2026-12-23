"""T4 (spec dpdpa-wiki-platform, AC3-AC5, E3, E5, E13): fused retrieval that returns only law."""

import json
import statistics
import time
from types import SimpleNamespace

import pytest

from src.reasoning import reasoning_engine as re_mod
from src.reasoning.fusion import fuse
from src.reasoning.reasoning_engine import GroundedReasoningEngine
from src.storage.db_client import DatabaseClient

ACT = "urn:ki:in:dpdp:act:2023:sec:"
RULE = "urn:ki:in:dpdp:rules:2025:rule:"


def ko(urn, title, text, credibility="primary", label=None, cited=None):
    row = {
        "urn": urn, "version": 1, "type": "Act" if ":act:" in urn else "Rule", "title": title,
        "summary": text[:60], "date": "2025-11-13", "confidence_score": 1.0,
        "interpretation_stance": "verbatim", "business_impact": {}, "evidence": [],
        "linked_objects": [], "entities": [], "relations": [],
        "body": {"full_text": text, "entities": []},
    }
    if credibility is not None:
        row["source_credibility"] = credibility
    if label:
        row["body"]["provision"] = label
    if cited:
        row["body"]["cited"] = cited
    return row


def law():
    return [
        ko(ACT + "6", "Section 6 — Consent", "The consent given shall be free, specific and informed.", label="S6"),
        ko(ACT + "8", "Section 8 — General obligations of Data Fiduciary",
           "A Data Fiduciary shall protect personal data in its possession. " * 3
           + "It shall take reasonable security safeguards to prevent leakage.", label="S8"),
        ko(ACT + "33", "Section 33 — Penalties", "The Board may impose a monetary penalty.", label="S33"),
        ko(ACT + "43", "Section 43 — Power to remove difficulties", "The Government may remove difficulties.", label="S43"),
        ko(RULE + "7", "Rule 7 — Intimation of personal data breach",
           "Intimate the Board of the breach within seventy-two hours.", label="R7"),
    ]


def engine_for(rows, vectors=()):
    db = DatabaseClient("sqlite:///:memory:")
    db.supabase = None
    for row in rows:
        db.publish_ko(row)
    engine = GroundedReasoningEngine(db_client=db)
    engine._query_pinecone_vectors = lambda _q: list(vectors)
    return engine


def urns(results):
    return [r["urn"] for r in results]


# ---------------------------------------------------------------- fusion

def test_fusion_is_standard_rrf_with_equal_weights():
    # b: 1/62 + 1/61 beats a: 1/61 and c: 1/62
    assert fuse({"vector": ["a", "b"], "keyword": ["b", "c"]}, [], 10) == [
        ("b", ["vector", "keyword"]), ("a", ["vector"]), ("c", ["keyword"])]


def test_exact_hits_come_first_and_keep_their_order():
    got = fuse({"vector": ["a", "b"], "keyword": ["a"]}, ["z", "b"], 10)
    assert got == [("z", ["exact"]), ("b", ["exact", "vector"]), ("a", ["vector", "keyword"])]


def test_fusion_is_capped_and_ties_are_stable():
    assert [u for u, _ in fuse({"vector": ["a"], "keyword": ["b"]}, [], 1)] == ["a"]


# ---------------------------------------------------------------- AC5: only law comes back

@pytest.mark.parametrize("credibility", [None, "secondary", "market", "", "Primary"])
def test_ac5_the_best_match_is_dropped_unless_it_is_primary_law(credibility):
    best = ko("urn:x:blog", "Encryption leakage safeguards guide", "encryption leakage safeguards " * 5,
              credibility=credibility, cited=["S33"])
    got = engine_for(law() + [best], vectors=["urn:x:blog", ACT + "8"]).retrieve_context("security safeguards leakage")
    assert "urn:x:blog" not in urns(got)
    assert ACT + "8" in urns(got)
    assert ACT + "33" not in urns(got)  # and an unmarked object is not a signpost either


def test_ac5_an_answer_points_to_the_law_it_cites_and_is_never_returned():
    answer = ko("urn:ki:in:dpdp:qa:fine", "How big is the fine for a leak?", "SECRET DRAFT WORDS fine leak",
                credibility="primary-derived", cited=["S33", "S99"])
    engine = engine_for(law() + [answer], vectors=["urn:ki:in:dpdp:qa:fine"])
    got = engine.retrieve_context("How big is the fine for leakage of personal data?")
    assert "urn:ki:in:dpdp:qa:fine" not in urns(got)
    [s33] = [r for r in got if r["urn"] == ACT + "33"]
    assert s33["match"] == ["signpost"]
    prompt = engine.construct_grounded_prompt("q", got)
    assert "SECRET DRAFT WORDS" not in prompt and "urn:ki:in:dpdp:qa:" not in prompt


# ---------------------------------------------------------------- AC3: exact provisions

@pytest.mark.parametrize("query, urn", [
    ("What does Section 8(6) say?", ACT + "8"), ("explain sec 8", ACT + "8"), ("s. 8 duties", ACT + "8"),
    ("Rule 7 timeline", RULE + "7"), ("R7", RULE + "7"), ("rule 7(2)", RULE + "7"),
    ("धारा 8 क्या है", ACT + "8"), ("नियम 7", RULE + "7"),
])
def test_ac3_a_named_provision_is_in_the_top_three(query, urn):
    got = engine_for(law(), vectors=[ACT + "33", ACT + "6", ACT + "43"]).retrieve_context(query)
    [hit] = [r for r in got[:3] if r["urn"] == urn]
    assert "exact" in hit["match"]


@pytest.mark.parametrize("query", ["Section 43A of the IT Act", "CERT-In 6 hours"])
def test_ac3_another_statute_matches_nothing_exactly(query):
    got = engine_for(law(), vectors=[ACT + "43"]).retrieve_context(query)
    assert all("exact" not in r["match"] for r in got)


# ---------------------------------------------------------------- lanes and the refusal floor

def test_keyword_lane_reads_the_whole_provision_not_its_summary():
    got = engine_for(law()).retrieve_context("leakage safeguards")
    assert urns(got)[0] == ACT + "8" and "keyword" in got[0]["match"]


def test_below_the_relevance_floor_nothing_is_returned_and_no_vector_call_is_made():
    engine = engine_for(law())
    engine._query_pinecone_vectors = lambda _q: pytest.fail("a refused question must not be embedded")
    assert engine.retrieve_context("sourdough bread recipe") == []
    assert engine.retrieve_context("what is the") == []


def test_plain_words_pass_the_floor_through_an_answer_that_uses_them():
    # The Act never says "small business" or "privacy program"; a stored answer does.
    answer = ko("urn:ki:in:dpdp:qa:small", "Do small businesses need a privacy program?", "small business privacy program",
                credibility="primary-derived", cited=["S8"])
    question = "Must small businesses run a privacy program?"
    assert engine_for(law()).retrieve_context(question) == []
    assert urns(engine_for(law() + [answer]).retrieve_context(question)) == [ACT + "8"]


def test_a_hindi_question_is_left_to_the_vector_lane():
    got = engine_for(law(), vectors=[ACT + "6"]).retrieve_context("सहमति कैसी होनी चाहिए?")
    assert urns(got) == [ACT + "6"]


def test_results_are_capped_at_ten():
    many = [ko(ACT + str(n), f"Section {n}", "personal data processing", label=f"S{n}") for n in range(1, 21)]
    assert len(engine_for(many).retrieve_context("personal data processing")) == 10


def test_pinecone_is_asked_for_ten_law_vectors_only(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "k")
    monkeypatch.delenv("OFFLINE_MODE", raising=False)
    monkeypatch.setitem(re_mod._PINECONE_HOSTS, "dpdpa-knowledge", "h.example")
    monkeypatch.delenv("PINECONE_INDEX_NAME", raising=False)
    sent = {}

    def post(url, headers=None, json=None, timeout=None):
        sent.update(json)
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"matches": []})
    monkeypatch.setattr(re_mod.requests, "post", post)
    GroundedReasoningEngine(model_client=SimpleNamespace(embed=lambda t: [0.1]))._query_pinecone_vectors("q")
    assert sent["topK"] == 10
    assert sent["filter"] == {"type": {"$in": ["Act", "Rule"]}}


# ---------------------------------------------------------------- the cached index

class Store:
    """A Supabase client that serves pages and counts reads."""

    def __init__(self, rows):
        self.rows, self.reads, self.down = rows, 0, False

    def table(self, _n): return self
    def select(self, *_a): return self
    def is_(self, *_a): return self
    def order(self, *_a): return self

    def range(self, a, b):
        self.span = (a, b)
        return self

    def execute(self):
        if self.down:
            raise RuntimeError("store down")
        self.reads += 1
        a, b = self.span
        return SimpleNamespace(data=self.rows[a:b + 1])


def supabase_engine(rows):
    store = Store([{**r, "legal_time_start": "2025-11-13T00:00:00"} for r in rows])
    engine = GroundedReasoningEngine(db_client=SimpleNamespace(supabase=store))
    engine._query_pinecone_vectors = lambda _q: []
    return engine, store


def test_the_store_is_read_once_in_ten_minutes(monkeypatch):
    engine, store = supabase_engine(law())
    now = [1000.0]
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    engine.retrieve_context("consent")
    now[0] += 599
    engine.retrieve_context("penalty")
    assert store.reads == 1
    now[0] += 2
    engine.retrieve_context("penalty")
    assert store.reads == 2


def test_a_store_outage_keeps_the_last_good_index_and_an_empty_one_is_retried(monkeypatch):
    engine, store = supabase_engine(law())
    now = [1000.0]
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    store.down = True
    assert engine.retrieve_context("consent") == []
    store.down = False
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]
    store.down, now[0] = True, now[0] + 601
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]


def test_every_page_of_a_large_store_is_read():
    filler = [ko(f"urn:x:{n}", "filler", "filler", credibility="secondary") for n in range(1000)]
    engine, store = supabase_engine(filler + law())
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]
    assert store.reads == 2


def test_git_ledger_is_used_only_when_the_store_holds_no_law(tmp_path):
    (tmp_path / "objects").mkdir()
    for n, row in enumerate(law() + [ko("urn:x:old", "Consent blog", "consent", credibility=None)]):
        (tmp_path / "objects" / f"{n}.json").write_text(json.dumps(row))
    ledger = SimpleNamespace(base_dir=str(tmp_path))
    assert urns(GroundedReasoningEngine(git_ledger=ledger).retrieve_context("consent")) == [ACT + "6"]
    engine = engine_for([r for r in law() if r["urn"] != ACT + "6"])
    engine.git_ledger = ledger
    assert engine.retrieve_context("consent free specific informed") == []


# ---------------------------------------------------------------- E13

def test_latency_stays_under_300_ms_median():
    rows = law() + [ko(f"urn:ki:in:dpdp:qa:{n}", f"Question {n} on consent and breach", "answer text " * 60,
                       credibility="primary-derived", cited=["S6", "R7"]) for n in range(500)]
    engine = engine_for(rows)
    took = []
    for _ in range(20):
        start = time.perf_counter()
        engine.retrieve_context("When must a breach be reported and is consent needed?")
        took.append(time.perf_counter() - start)
    assert statistics.median(took) < 0.3
