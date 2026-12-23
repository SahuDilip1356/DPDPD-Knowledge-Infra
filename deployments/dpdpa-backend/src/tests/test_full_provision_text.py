"""Ask shows its model the whole provision and the date it starts.

Checks F1-F4 and F6: specs/ask-full-provision-text/evals.md.
"""

import os
from types import SimpleNamespace

import pytest

from src.reasoning.reasoning_engine import GroundedReasoningEngine
from src.schemas.corpus_contract import PROVISIONS_PATH, load_law
from src.storage.db_client import DatabaseClient

pytestmark = pytest.mark.skipif(not os.path.exists(PROVISIONS_PATH),
                                reason="the law file ships outside this package")
LAW = load_law() if os.path.exists(PROVISIONS_PATH) else {}
PATHS = [(store, search) for store in ("sqlite", "supabase") for search in ("vector", "keyword")]


def stored_row(label):
    """A provision as build_knowledge_objects.primary_row stores it."""
    p, text = LAW[label], LAW[label]["text"]
    act = p["kind"] in ("section", "act-schedule")
    start = "2023-08-11" if act else p["in_force_from"]
    return {
        "urn": p["urn"], "version": 1, "type": "Act" if act else "Rule", "title": p["title"],
        "summary": text[:1500] + (" …" if len(text) > 1500 else ""),
        "date": start, "legal_time_start": start, "confidence_score": 1.0,
        "source_credibility": "primary", "interpretation_stance": "verbatim",
        "body": {"full_text": text, "provision": label, "in_force_from": p["in_force_from"], "entities": []},
        "business_impact": {}, "linked_objects": [], "entities": [], "relations": [],
        "evidence": [{"id": "ev-1", "source_urn": "urn:ki:in:dpdp:source:test",
                      "coordinates": {"section": label}, "citation_text": text[:300]}],
    }


class FakeSupabase:
    """Answers the two queries retrieval makes; every filter returns the same rows."""

    def __init__(self, rows):
        self.rows = rows

    def __getattr__(self, _name):
        return lambda *a, **k: self

    def execute(self):
        return SimpleNamespace(data=self.rows)


def prompt_for(label, store="sqlite", search="vector"):
    row = stored_row(label)
    if store == "sqlite":
        db = DatabaseClient("sqlite:///:memory:")
        db.supabase = None
        db.publish_ko(row)
    else:
        db = SimpleNamespace(supabase=FakeSupabase([row]))
    engine = GroundedReasoningEngine(db_client=db)
    engine._query_pinecone_vectors = lambda _q: [row["urn"]] if search == "vector" else []
    found = engine.retrieve_context(row["title"])
    assert [ko["urn"] for ko in found] == [row["urn"]]
    return engine.construct_grounded_prompt(row["title"], found)


@pytest.mark.parametrize("label", sorted(LAW))
def test_f1_the_whole_provision_is_shown(label):
    prompt = prompt_for(label)
    assert LAW[label]["text"] in prompt
    assert " …" not in prompt


@pytest.mark.parametrize("store,search", PATHS)
def test_f2_every_retrieval_path_shows_it(store, search):
    assert LAW["S8"]["text"] in prompt_for("S8", store, search)


@pytest.mark.parametrize("label,lines", [
    ("S8", ["In force from 13 May 2027: section 8."]),                              # F3
    ("R7", ["In force from 13 May 2027: rule 7."]),
    ("S1", ["In force from 13 November 2025: section 1(2)."]),                       # F4
    ("S6", ["In force from 13 May 2027: section 6(1)-(8), (10).",
            "In force from 13 November 2026: section 6(9)."]),
    ("S27", ["In force from 13 May 2027: section 27, except 27(1)(d).",
             "In force from 13 November 2026: section 27(1)(d)."]),
    ("S44", ["In force from 13 November 2025: section 44(1), (3).",
             "In force from 13 May 2027: section 44(2)."]),
])
def test_f3_f4_start_dates_come_before_the_text(label, lines):
    prompt = prompt_for(label)
    assert " ".join(lines) + "\n" + LAW[label]["text"][:200] in prompt


def test_f4_no_date_is_shown_for_section_1_1():
    prompt = prompt_for("S1")
    assert "section 1(1)" not in prompt and "11 August 2023" not in prompt
    assert "2023-08-11" not in prompt


def test_f6_no_bare_date_line():
    assert "\nDate: " not in prompt_for("S8")
