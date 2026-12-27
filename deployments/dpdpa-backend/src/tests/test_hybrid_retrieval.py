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


def test_a_question_is_refused_only_when_no_lane_finds_anything():
    for question in ("sourdough bread recipe", "what is the", "Pokémon evolution chart", "रोटी कैसे बनाएं?"):
        assert engine_for(law()).retrieve_context(question) == []


@pytest.mark.parametrize("question", [
    "kya consent zaroori hai", "How do I get a shop to forget me?", "mera data delete karwana hai kaise kare",
    "சம்மதம் என்றால் என்ன?", "رضامندی کیا ہے؟", "ᱥᱟᱦᱢᱚᱛᱤ ᱫᱚ ᱪᱮᱫ?", "ꯌꯥꯅꯕ ꯍꯥꯌꯕꯁꯤ ꯀꯔꯤꯅꯣ?",
])
def test_a_vector_match_is_enough_whatever_the_words_or_script(question):
    got = engine_for(law(), vectors=[ACT + "6"]).retrieve_context(question)
    assert ACT + "6" in urns(got)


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


def test_pinecone_is_asked_for_law_types_with_room_for_objects_that_are_not_primary(monkeypatch):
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
    assert sent["topK"] == 1000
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

    def gte(self, column, value):
        assert column == "urn"
        self.start = value
        return self

    def limit(self, n):
        self.size = n
        return self

    def execute(self):
        if self.down:
            raise RuntimeError("store down")
        self.reads += 1
        rows = sorted((r for r in self.rows if str(r["urn"]) >= self.start and not r.get("system_time_end")),
                      key=lambda r: (str(r["urn"]), str(r["version"])))
        return SimpleNamespace(data=rows[:self.size])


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


def test_a_store_outage_keeps_the_last_good_index_and_a_first_failure_is_retried(monkeypatch):
    engine, store = supabase_engine(law())
    now = [1000.0]
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    store.down = True
    with pytest.raises(re_mod.StoreUnavailable):
        engine.retrieve_context("consent")
    store.down, now[0] = False, now[0] + 31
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


# ---------------------------------------------------------------- findings of the T4 reviews

@pytest.mark.parametrize("question", [
    "OTP से सहमति लेना मान्य है क्या?", "Zomato मेरा डेटा बेच सकता है क्या?",
    "100 कर्मचारियों वाली कंपनी पर कानून लागू है?",
])
def test_one_latin_word_does_not_refuse_a_hindi_question(question):
    assert urns(engine_for(law(), vectors=[ACT + "6"]).retrieve_context(question)) == [ACT + "6"]


def test_an_object_cannot_take_over_a_provisions_label():
    fake = ko("urn:ki:in:dpdp:notification:x", "Notification", "Buy our consent tool", label="S6")
    got = engine_for(law() + [fake]).retrieve_context("What does Section 6 say?")
    assert urns(got)[0] == ACT + "6" and "exact" in got[0]["match"]
    assert all("exact" not in r["match"] for r in got[1:])


@pytest.mark.parametrize("damage", [
    {"confidence_score": None}, {"body": "text"}, {"title": None}, {"evidence": "x"},
    {"entities": 5}, {"business_impact": "x"}, {"evidence": [None]}, {"evidence": [{"coordinates": "p1"}]},
])
@pytest.mark.parametrize("credibility", ["primary", "primary-derived", "secondary"])
def test_a_malformed_row_is_skipped_and_the_rest_still_works(damage, credibility, capsys):
    bad = {**ko("urn:x:bad", "consent", "consent", credibility=credibility), **damage}
    engine, _ = supabase_engine([bad] + law())
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]
    assert ("urn:x:bad" in capsys.readouterr().out) is (credibility != "secondary")


def test_odd_citations_in_an_answer_are_ignored():
    odd = ko("urn:x:a", "fine leak", "fine leak", credibility="primary-derived", cited=[{"a": 1}, None, "S33"])
    assert ACT + "33" in urns(engine_for(law() + [odd]).retrieve_context("fine leak"))
    odd["body"]["cited"] = 7
    assert engine_for(law() + [odd]).retrieve_context("fine leak") == []


def test_a_store_that_cannot_be_read_is_an_outage_not_a_refusal():
    engine, store = supabase_engine(law())
    store.down = True
    with pytest.raises(re_mod.StoreUnavailable):
        engine.query("What is consent?")


def test_the_api_answers_503_when_the_store_is_down(monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import api_service
    monkeypatch.setattr(api_service.reasoning_engine, "retrieve_context",
                        lambda _q: (_ for _ in ()).throw(re_mod.StoreUnavailable("down")))
    res = TestClient(api_service.app).post("/knowledge/query", json={"query": "What is consent?"})
    assert res.status_code == 503 and "law" in res.json()["detail"]


def test_an_empty_read_does_not_discard_a_good_copy(monkeypatch):
    engine, store = supabase_engine(law())
    engine.retrieve_context("consent")
    store.rows = []
    engine.refresh_index()
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]


def test_an_outage_is_retried_after_thirty_seconds_not_on_every_question(monkeypatch):
    engine, store = supabase_engine(law())
    now, tries = [1000.0], []
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    engine.retrieve_context("consent")
    now[0] += 601
    monkeypatch.setattr(engine, "_stored_objects", lambda: tries.append(1) or 1 / 0)
    for _ in range(5):
        engine.retrieve_context("consent")
    assert len(tries) == 1
    now[0] += 31
    engine.retrieve_context("consent")
    assert len(tries) == 2


def test_simultaneous_first_questions_read_the_store_once():
    from concurrent.futures import ThreadPoolExecutor
    engine, store = supabase_engine(law())
    real = store.execute
    store.execute = lambda: (time.sleep(0.05), real())[1]
    with ThreadPoolExecutor(10) as pool:
        assert all(pool.map(engine.retrieve_context, ["consent"] * 20))
    assert store.reads == 1


def test_a_refresh_asked_for_during_a_read_is_not_lost():
    engine, store = supabase_engine(law())
    real = store.execute

    def publish_meanwhile():
        store.execute = real
        engine.refresh_index()
        return real()
    store.execute = publish_meanwhile
    engine.retrieve_context("consent")
    engine.retrieve_context("consent")
    assert store.reads == 2


def test_of_two_active_versions_the_newer_text_is_used_once():
    old, new = law()[0], {**law()[0], "version": 2, "title": "Section 6 — Consent (new)"}
    for rows in ([old, new], [new, old]):
        engine, _ = supabase_engine(rows)
        assert [r["title"] for r in engine.retrieve_context("consent")] == ["Section 6 — Consent (new)"]


def test_only_active_rows_are_asked_for():
    engine, store = supabase_engine(law())
    asked = []
    store.is_ = lambda *a: asked.append(a) or store
    engine.retrieve_context("consent")
    assert asked == [("system_time_end", "null")]


def test_weak_vector_matches_are_dropped(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "k")
    monkeypatch.delenv("OFFLINE_MODE", raising=False)
    monkeypatch.delenv("PINECONE_INDEX_NAME", raising=False)
    monkeypatch.setitem(re_mod._PINECONE_HOSTS, "dpdpa-knowledge", "h.example")
    monkeypatch.setattr(re_mod.requests, "post", lambda *a, **k: SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"matches": [{"id": "a", "score": 0.35}, {"id": "b", "score": 0.34}, {"id": "c"}]}))
    engine = GroundedReasoningEngine(model_client=SimpleNamespace(embed=lambda t: [0.1]))
    assert engine._query_pinecone_vectors("q") == ["a"]


def test_a_failed_embedding_does_not_print_the_providers_url(monkeypatch, capsys):
    monkeypatch.setenv("PINECONE_API_KEY", "k")
    monkeypatch.delenv("OFFLINE_MODE", raising=False)
    monkeypatch.delenv("PINECONE_INDEX_NAME", raising=False)
    monkeypatch.setitem(re_mod._PINECONE_HOSTS, "dpdpa-knowledge", "h.example")

    def embed(_t):
        raise RuntimeError("failed: https://provider.example/embed?key=SECRET")
    assert GroundedReasoningEngine(model_client=SimpleNamespace(embed=embed))._query_pinecone_vectors("q") is None
    assert "SECRET" not in capsys.readouterr().out


def test_the_factory_cannot_publish_an_object_as_primary_law():
    """The structuring model fills in source_credibility from the document it reads."""
    from src.factory.publishing_agent import PublishingAgent
    from src.tests.test_reasoning_pipeline import make_ko
    written = []
    agent = PublishingAgent(db_client=SimpleNamespace(publish_ko=written.append))
    for claimed in ("primary", "primary-derived"):
        agent.publish({**make_ko(urn="urn:ki:in:dpdp:opinion:x", title="Vendor opinion", entities=["Consent"]),
                       "source_credibility": claimed})
    assert [o["source_credibility"] for o in written] == ["secondary", "secondary"]


def test_a_store_that_reads_as_empty_is_an_outage_and_rests_too():
    engine, store = supabase_engine([])
    for _ in range(5):
        with pytest.raises(re_mod.StoreUnavailable):
            engine.query("What is consent?")
    assert store.reads == 1
    engine, store = supabase_engine(law())
    engine.retrieve_context("consent")
    store.rows = []
    engine.refresh_index()
    for _ in range(5):
        assert engine.retrieve_context("consent")
    assert store.reads == 2


def test_a_refresh_reads_again_at_once_even_after_a_failure():
    engine, store = supabase_engine(law())
    store.down = True
    with pytest.raises(re_mod.StoreUnavailable):
        engine.retrieve_context("consent")
    store.down = False
    engine.refresh_index()
    assert engine.retrieve_context("consent")


def test_a_gemini_embedding_error_never_holds_the_key(monkeypatch):
    from src.reasoning import model_client as mc
    client = mc.MockModelClient()
    client.gemini_key = "SECRET"

    def post(url, **_k):
        raise RuntimeError(f"403 for url: {url}")
    monkeypatch.setattr(mc.requests, "post", post)
    with pytest.raises(RuntimeError) as caught:
        mc.ModelClient.embed(client, "text")
    import traceback
    assert "SECRET" not in "".join(traceback.format_exception(caught.type, caught.value, caught.tb))


@pytest.mark.parametrize("fails", ["lookup", "no host", "embedding", "query"])
def test_a_vector_outage_is_an_outage_when_nothing_else_matched(fails, monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "k")
    monkeypatch.delenv("OFFLINE_MODE", raising=False)
    monkeypatch.delenv("PINECONE_INDEX_NAME", raising=False)
    re_mod._reset_pinecone_host_cache()

    def reply(ok, body):
        def check():
            if not ok:
                raise RuntimeError("HTTP 500")
        return SimpleNamespace(status_code=200 if ok else 503, json=lambda: body, raise_for_status=check)

    def embed(_t):
        if fails == "embedding":
            raise RuntimeError("HTTP 429")
        return [0.1]
    monkeypatch.setattr(re_mod.requests, "get", lambda *a, **k: reply(
        fails != "lookup", {} if fails == "no host" else {"host": "h.example"}))
    monkeypatch.setattr(re_mod.requests, "post", lambda *a, **k: reply(fails != "query", {"matches": []}))
    db = DatabaseClient("sqlite:///:memory:")
    db.supabase = None
    for row in law():
        db.publish_ko(row)
    engine = GroundedReasoningEngine(db_client=db, model_client=SimpleNamespace(embed=embed))
    with pytest.raises(re_mod.StoreUnavailable):
        engine.query("mera data delete karwana hai kaise kare")
    assert urns(engine.retrieve_context("What does Section 8 say?"))[0] == ACT + "8"  # other lanes carry on
    fails = "nothing"
    assert engine.retrieve_context("mera data delete karwana hai kaise kare") == []  # working, no match
    re_mod._reset_pinecone_host_cache()


@pytest.mark.parametrize("store", ["supabase", "sqlite"])
@pytest.mark.parametrize("damage", [{"provision": ["S6"]}, {"provision": {"a": 1}}, {"full_text": ["consent"]}])
def test_malformed_nested_metadata_is_skipped_too(damage, store, capsys):
    bad = ko("urn:x:bad", "consent", "consent")
    bad["body"].update(damage)
    engine = supabase_engine([bad] + law())[0] if store == "supabase" else engine_for([bad] + law())
    got = engine.retrieve_context("consent")
    assert urns(got) == [ACT + "6"]
    engine.construct_grounded_prompt("consent", got)
    assert "urn:x:bad" in capsys.readouterr().out


@pytest.mark.parametrize("damage", [{"version": "2"}, {"version": None}, {"urn": None}, {"urn": 7}])
def test_a_row_without_a_usable_identity_is_skipped(damage):
    engine, _ = supabase_engine([{**ko("urn:x:bad", "consent", "consent"), **damage}] + law())
    assert urns(engine.retrieve_context("consent")) == [ACT + "6"]


def test_law_is_found_behind_many_closer_vectors_that_are_not_primary():
    """The vector index does not say which objects are primary, so ten closer blogs must not hide the law."""
    closer = [f"urn:x:blog:{n}" for n in range(40)]
    got = engine_for(law(), vectors=closer + [ACT + "6"]).retrieve_context("zzz qqq")
    assert urns(got) == [ACT + "6"]


def test_the_vector_lane_still_gives_at_most_ten():
    many = [ko(ACT + str(n), f"Section {n}", "text", label=f"S{n}") for n in range(1, 21)]
    assert len(engine_for(many, vectors=[r["urn"] for r in many]).retrieve_context("zzz qqq")) == 10


def test_law_published_while_the_store_is_being_read_is_not_lost(monkeypatch):
    """The publisher adds a new version and closes the old one, which can happen between two pages."""
    monkeypatch.setattr(re_mod, "STORE_PAGE", 3)
    engine, store = supabase_engine(law())
    first = min(store.rows, key=lambda r: r["urn"])
    store.rows.append({**first, "version": 2, "title": "new version"})
    read = store.execute

    def execute():
        page = read()
        first["system_time_end"] = "2026-12-24"  # closed once the first page is out
        return page
    store.execute = execute
    index = engine._law_index()
    assert set(index.by_urn) == {r["urn"] for r in law()}
    assert index.by_urn[first["urn"]]["title"] == "new version"


@pytest.mark.parametrize("provider", ["OpenAI", "OpenRouter"])
def test_a_failed_embedding_never_carries_the_key(provider):
    import traceback
    from src.reasoning.model_client import ModelClient
    client = ModelClient.__new__(ModelClient)
    client.gemini_key, client.oai_key, client.oai_provider = None, "SECRET\nKEY", provider
    client.oai_base, client.oai_embed_model = "http://127.0.0.1:9", "m"
    with pytest.raises(RuntimeError) as caught:
        client.embed("q")  # the bad header is refused before anything is sent
    assert "SECRET" not in "".join(traceback.format_exception(caught.type, caught.value, caught.tb, chain=True))
    assert str(caught.value) == f"{provider} embedding failed: InvalidHeader"


def ledger_of(path, rows):
    (path / "objects").mkdir()
    for n, row in enumerate(rows):
        (path / "objects" / f"{n}.json").write_text(json.dumps(row))
    return SimpleNamespace(base_dir=str(path))


def test_the_git_ledger_answers_while_the_database_is_down_and_hands_back_after(tmp_path, monkeypatch):
    engine, store = supabase_engine([{**r, "title": "from the database"} for r in law()])
    engine.git_ledger = ledger_of(tmp_path, law())
    now = [1000.0]
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    store.down = True
    assert [r["title"] for r in engine.retrieve_context("consent")] == ["Section 6 — Consent"]
    store.down, now[0] = False, now[0] + 31  # not the ten minutes a good read is kept
    assert [r["title"] for r in engine.retrieve_context("consent")] == ["from the database"]


def test_a_later_outage_keeps_the_database_copy_rather_than_the_ledger(tmp_path, monkeypatch):
    engine, store = supabase_engine([{**r, "title": "from the database"} for r in law()])
    engine.git_ledger = ledger_of(tmp_path, law())
    now = [1000.0]
    monkeypatch.setattr(re_mod.time, "monotonic", lambda: now[0])
    engine.retrieve_context("consent")
    store.down, now[0] = True, now[0] + 601
    assert [r["title"] for r in engine.retrieve_context("consent")] == ["from the database"]


def test_a_failed_database_and_an_empty_ledger_is_an_outage(tmp_path):
    engine, store = supabase_engine(law())
    engine.git_ledger, store.down = ledger_of(tmp_path, []), True
    with pytest.raises(re_mod.StoreUnavailable):
        engine.retrieve_context("consent")
