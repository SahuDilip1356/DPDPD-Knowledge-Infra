"""Ask shows its model the whole provision and the date it starts.

Checks F1-F8: specs/ask-full-provision-text/evals.md.
"""

import os
import re
from types import SimpleNamespace

import pytest

from src.reasoning.keyword_ranker import ko_text
from src.reasoning.provision_text import STARTS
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


# ---------------------------------------------------------------- F5: the date table

def named_in_the_notification():
    """{part of the Act: date}, read from the words of G.S.R. 843(E)."""
    path = os.path.join(os.path.dirname(__file__), "fixtures", "gsr_843e_2025.txt")
    with open(path, encoding="utf-8") as f:
        clauses = f.read().split("\n")[1:4]
    found = {}
    for clause, day in zip(clauses, ("2025-11-13", "2026-11-13", "2027-05-13")):
        words = clause.split("provision", 1)[1]

        def note(part):
            assert part not in found, f"{part} is named twice"
            found[part] = day

        def take(pattern, parts):
            nonlocal words
            for m in re.finditer(pattern, words):
                for part in parts(m):
                    note(part)
            words = re.sub(pattern, " ", words)

        take(r"section (\d+) except clause \((\w)\) of sub-section \((\d)\) of the said section",
             lambda m: [f"{m[1]} except {m[1]}({m[3]})({m[2]})"])
        take(r"clause \((\w)\) of sub-section \((\d)\) of section (\d+)", lambda m: [f"{m[3]}({m[2]})({m[1]})"])
        take(r"sub-sections? ((?:\(\d+\)|,| |and|to)+) of section (\d+)",
             lambda m: [f"{m[2]}({n})" for n in numbers(m[1])])
        for n in numbers(words):
            note(str(n))
    return found


def numbers(words):
    """Every number in a list such as "3 to 5, 7 and 9", with ranges filled in."""
    spans = re.findall(r"(\d+)\)?(?: to |-)\(?(\d+)|(\d+)", words)
    return [n for a, b, c in spans for n in (range(int(a), int(b) + 1) if a else [int(c)])]


def parts_of(name):
    """The table's "section 6(1)-(8), (10)" as ["6(1)", ..., "6(10)"]."""
    if ", except " in name:
        return [name.replace("section ", "").replace(",", "")]
    number, subs = re.fullmatch(r"section (\d+)(.*)", name).groups()
    if not subs or re.search(r"\([a-z]\)", subs):
        return [number + subs]
    return [f"{number}({n})" for n in numbers(subs)]


def test_f5_the_act_dates_are_the_ones_the_notification_names():
    table = {part: e["from"] for label, entries in STARTS.items() if re.fullmatch(r"S\d+", label)
             for e in entries for part in parts_of(e["provision"])}
    assert table == named_in_the_notification()


def test_f5_the_table_covers_every_provision_and_agrees_on_the_rules():
    assert set(STARTS) == set(LAW)
    for label, p in LAW.items():
        dated = [(part, e["from"]) for e in STARTS[label] for part in site_parts(label, e["provision"])]
        ask = dict(dated)
        assert len(ask) == len(dated), f"{label}: a part is dated twice"
        site = {unit: x["from"] for x in p.get("in_force_parts", []) for unit in x["units"]}
        # A section listed part by part has no date for the rest, so none is expected.
        if not p.get("in_force_by_part"):
            site["rest"] = p["in_force_from"]
        assert ask == site, label


DATED_APART = {"S1": ["2"], "S6": ["9"], "S27": ["1(d)"], "S44": ["1", "2", "3"]}


def site_parts(label, name):
    """The parts one line of Ask's table dates, as the site names them: "9", "1(d)" or "rest"."""
    units = [] if ", except " in name else [
        re.sub(r"^\((\d+)\)", r"\1", part[len(label) - 1:]) for part in parts_of(name)] if label in DATED_APART else []
    return [u for u in units if u in DATED_APART[label]] or ["rest"]


def test_f5_every_line_names_its_own_provision():
    for label, entries in STARTS.items():
        if label[0] == "R":
            assert [e["provision"] for e in entries] == [f"rule {label[1:]}"]
        elif label != "ACT-SCHEDULE" and label[0] == "S" and label[1].isdigit():
            assert all(re.match(rf"section {label[1:]}(?!\d)", e["provision"]) for e in entries), label


@pytest.mark.parametrize("label", [k for k in STARTS if "SCH" in k])
def test_f5_a_schedule_starts_with_the_provision_it_works_through(label):
    (entry,) = STARTS[label]
    kind, named = re.search(r"through (section|rule)s? ([^)]*\)?[^)]*(?:\(\d\))?)\)$", entry["provision"]).groups()
    through = re.findall(r"(?<!\()\b(\d+)", named)
    assert through
    # The Schedule's own heading, such as "[See rules 5(1) and 16]". The Act's line leaves out the
    # sub-section, as Dilip approved: "applied through section 33", not 33(1).
    heading = re.search(r"\[See (?:section|rule)s? ([^\]]+)\]", LAW[label]["text"]).group(1)
    assert named == (heading.replace("33(1)", "33") if label == "ACT-SCHEDULE" else heading)
    title = "Schedule" if label == "ACT-SCHEDULE" else f"{label[4:].title()} Schedule"
    assert entry["provision"].startswith(f"{title} (")
    for n in through:
        assert title in LAW[("S" if kind == "section" else "R") + n]["text"]
        assert [e["from"] for e in STARTS[("S" if kind == "section" else "R") + n]] == [entry["from"]]


# ---------------------------------------------------------------- F7, F8

def test_f7_other_objects_keep_their_text():
    row = {**stored_row("S8"), "urn": "urn:ki:in:dpdp:qa:what-must-we-secure-1a2b3c4d",
           "interpretation_stance": "plain-language synthesis of primary law",
           "summary": "A reviewed answer."}
    prompt = GroundedReasoningEngine.construct_grounded_prompt(None, "q", [row])
    assert "Summary: A reviewed answer.\nConfidence Score:" in prompt
    assert "In force from" not in prompt


def test_f7_ranking_reads_the_summary_and_not_the_full_text():
    row = stored_row("S8")
    assert ko_text({**row, "body": {}}) == ko_text(row)


@pytest.mark.parametrize("body,dated", [({"provision": "S8"}, True), ({}, False), (None, False)])
def test_f8_missing_full_text_is_said_and_logged(body, dated, capsys):
    row = {**stored_row("S8"), "body": body}
    prompt = GroundedReasoningEngine.construct_grounded_prompt(None, "q", [row])
    assert "Only part of this provision's text is shown.\n" + row["summary"] in prompt
    assert ("In force from 13 May 2027: section 8." in prompt) is dated
    assert row["urn"] in capsys.readouterr().out


@pytest.mark.parametrize("label", sorted(LAW))
def test_f8_a_provision_not_marked_verbatim_is_never_shown_as_if_whole(label, capsys):
    """The factory names objects by the same URNs and sets no stance, so its text is unchecked."""
    row = {**stored_row(label), "interpretation_stance": None}
    prompt = GroundedReasoningEngine.construct_grounded_prompt(None, "q", [row])
    assert "Only part of this provision's text is shown.\n" + row["summary"] in prompt
    assert "In force from" not in prompt
    assert row["urn"] in capsys.readouterr().out
