"""E15 mutation run: switch off one check at a time; the test suite must fail every time.

Run: SETU_LAW_DIR=<law-import dir> python3 scripts/training_examples/mutation_run.py
Exits 1 if any mutant survives (the tests stayed green with a check switched off).
"""

import importlib
import io
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import check_examples as c  # noqa: E402
import test_check_examples  # noqa: E402
import convert_to_template as conv  # noqa: E402
import test_convert_to_template  # noqa: E402

NEVER = re.compile(r"(?!x)x")


def _no_parse_errors(orig):
    return lambda t: (orig(t)[0], [])


def _all_claims_good(claims, law):
    return [], [(i, cl) for i, cl in enumerate(claims, 1) if cl.get("cite") in law]


def _any_reference_in_quotes(quoted):
    """The round 1 rule: any section or rule a quote mentions, even of another Act."""
    ids = set()
    for qs in quoted.values():
        for q in qs:
            for m in re.finditer(r"\b(Rules?|rules?|Sections?|sections?) (\d+(?:(?:, | and | to )\d+)*)", q):
                prefix = "rules-r" if m.group(1).lower().startswith("rule") else "act-s"
                for a, b in re.findall(r"(\d+)(?: to (\d+))?", m.group(2)):
                    ids |= {f"{prefix}{n}" for n in range(int(a), int(b or a) + 1)}
    return ids


def _prose_check(i):
    def apply(m):
        m.PROSE_CHECKS[i] = lambda prose: []
    return apply


MUTANTS = {
    "E1 template required": lambda m: setattr(m, "check_has_template", lambda t: []),
    "E1 answer equals rendering": lambda m: setattr(m, "check_rendered", lambda a, r: []),
    "E2 parse errors": lambda m: setattr(m, "parse_template", _no_parse_errors(m.parse_template)),
    "E3 digits": _prose_check(0),
    "E4 characters": _prose_check(1),
    "E4 punctuation allowlist": lambda m: setattr(m, "PROSE_PUNCT", set(" .,")),
    "E5 unit and reference words": _prose_check(2),
    "E5 word list": lambda m: setattr(m, "UNIT_WORDS", {}),
    "E5 per cent": lambda m: setattr(m, "PER_CENT", NEVER),
    "E6 fuzzy": _prose_check(3),
    "E6 exempt list": lambda m: setattr(m, "FUZZY_EXEMPT", set()),
    "E6 length floor": lambda m: setattr(m, "FUZZY_MIN", 99),
    "E7 number words": _prose_check(4),
    "E7 English list": lambda m: setattr(m, "NUMBER_WORDS", m.HINGLISH_NUMBER_WORDS),
    "E7 Hinglish list": lambda m: setattr(m, "NUMBER_WORDS", m.ENGLISH_NUMBER_WORDS),
    "E7 joined number words": lambda m: setattr(m, "_COMPOUND", NEVER),
    "E7 Roman numerals": lambda m: setattr(m, "ROMAN", NEVER),
    "E9 ref slots": lambda m: setattr(m, "check_ref_slots", lambda s, law, q: []),
    "E10 figure slots": lambda m: setattr(m, "check_figure_slots", lambda s, law, q: []),
    "E11 date slots": lambda m: setattr(m, "check_date_slots", lambda s, law, need: []),
    "E11 pending dates": lambda m: setattr(m, "_pending", lambda *a: (set(), [])),
    "E12 notifications": lambda m: setattr(m, "check_notification_slots", lambda s: []),
    "E13 quotes": lambda m: setattr(m, "check_claims", _all_claims_good),
    "E13 word boundaries": lambda m: setattr(m, "_on_word_boundaries", lambda q, t: True),
    "E13 elision": lambda m: setattr(m, "ELISION", NEVER),
    "E13 quote length": lambda m: setattr(m, "MIN_QUOTE_WORDS", 1),
    "E13 labels": lambda m: setattr(m, "check_labels", lambda e: []),
    "E13 lanes and refusals": lambda m: setattr(m, "check_lane", lambda e, a: []),
    "E13 refusal phrase": lambda m: setattr(m, "REFUSAL", re.compile("")),
    "E13 duty words": lambda m: setattr(m, "DUTY_WORDS", NEVER),
    "E13 invented names": lambda m: setattr(m, "check_names", lambda a, law: []),
    "E13 known wrong words": lambda m: setattr(m, "KNOWN_WRONG_WORDS", NEVER),
    "check date validation": lambda m: setattr(m, "valid_date", lambda t: t),
    # Round 1 review: finer mutants
    "E13 number cut at quote start": lambda m: setattr(m, "_cuts_number_start", lambda q, p: False),
    "E13 number cut at quote end": lambda m: setattr(m, "_cuts_number_end", lambda q, n: False),
    "E2 no part on value slots": lambda m: setattr(m, "NO_PART_SLOTS", set()),
    "E10 money vs count": lambda m: setattr(m, "money", lambda text, rupees: m.amounts(text)),
    "E10 canonical period": lambda m: setattr(m, "_canonical_period", lambda v: True),
    "E10 same-sentence reference": lambda m: setattr(m, "_sentences", lambda pieces: []),
    "E9 date id named in a quote": lambda m: setattr(m, "_named_in_quotes", lambda q: set(m.LAW_IDS_ALL)),
    "E5 part markers": lambda m: setattr(m, "PART_MARKER", NEVER),
    "E7 month names": lambda m: setattr(m, "MONTH_NAMES", NEVER),
    "E7 high ordinals": lambda m: setattr(m, "HIGH_ORDINAL", NEVER),
    "E7 number+unit joined": lambda m: setattr(m, "_NUMBER_UNIT", NEVER),
    "E9 part structure": lambda m: setattr(m, "_marker_kind", lambda mk, parent: "num" if mk.isdigit() else "letter"),
    # Slots in claims, review round 2
    "E30 claim part holds its quote": lambda m: setattr(m, "_claim_part_holds_quote", lambda slots, law, cite, quote: []),
    "E10 capital only at sentence start": lambda m: setattr(m, "_starts_sentence", lambda pieces, slot: True),
    "E29 invented names in claims": lambda m: setattr(m, "_claim_prose_errs", (lambda f: lambda t, pieces, law: [
        e for e in f(t, pieces, law) if "not in the law text" not in e])(m._claim_prose_errs)),
    # Slots in claims, review round 3
    # Fail closed on part (E41)
    "E36 part words": lambda m: setattr(m, "PART_WORD", NEVER),
    "E36 subpart and x-part heads": lambda m: setattr(m, "PART_WORD", re.compile(r"(?i)(?<![A-Za-z])part[A-Za-z]*")),
    "E36 run-together labels": lambda m: setattr(m, "PART_WORD", re.compile(r"(?i)(?<![A-Za-z])(?:[A-Za-z]+-)?(?:sub-?)?parts?(?![A-Za-z])")),
    # Overlaps the E52 mutant below but is kept: only this one also lets "part" through after any
    # word ending in "in" ("within part", "Begin part"); E52_LEAKS pins both.
    "E36 in part before any word": lambda m: setattr(m, "_part_word_ok", (lambda f: lambda prose, mm: f(prose, mm) or (
        mm.group(0).lower() == "part" and prose[:mm.start()].lower().endswith("in ")))(m._part_word_ok)),
    "E36 part before any word": lambda m: setattr(m, "_part_word_ok", (lambda f: lambda prose, mm: f(prose, mm) or
        mm.group(0).lower() in ("part", "parts"))(m._part_word_ok)),
    "E52 take part and in part allowed again": lambda m: setattr(m, "_part_word_ok", (lambda f: lambda prose, mm: f(prose, mm) or (
        mm.group(0).lower() == "part" and bool(re.search(r"(?i)(?:\b(?:take|takes|took|taking|in)) $", prose[:mm.start()]))))(m._part_word_ok)),
    "E53 v2 any part of phrase": lambda m: setattr(m, "PART_PHRASE", re.compile(r"(?i)parts? of ")),
    "E54 v2 no label check after the phrase": lambda m: setattr(m, "_label_after", lambda rest: False),
    "E54 v2 label check only after plain spaces": lambda m: setattr(m, "_label_after", lambda rest: (
        lambda mm: bool(mm) and bool(m.LABEL_SHAPE.fullmatch(mm.group(1))))(re.match(r" +([A-Za-z]+)", rest))),
    "E54 v3 law labels za zb ob dropped": lambda m: setattr(m, "LABEL_SHAPE", re.compile(
        r"(?i)[a-z]|([a-z])\1|m{0,4}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3})")),
    "E54 v3 any full stop ends the sentence": lambda m: setattr(m, "_label_after", lambda rest: (
        lambda t: bool(t) and t.group(0).isalpha() and bool(m.LABEL_SHAPE.fullmatch(t.group(0))))(
        re.search(r"[A-Za-z]+|[.?!]", re.sub(r"^['’]s(?![A-Za-z])", "", rest)))),
    "E49 hyphen prefix before a listed word": lambda m: setattr(m, "_prefixed_ok", lambda w: False),
    "E38 E10 split skips e.g.": lambda m: setattr(m, "SPLIT_END", m.SENTENCE_END),
    "E40 empty input": lambda m: setattr(m, "read_rows", lambda path: [__import__("json").loads(x) for x in open(path) if x.strip()]),
    "E10 e.g. is not a sentence end": lambda m: setattr(m, "SENTENCE_END", re.compile(r"[.?!](?=\s|$)")),
    "E10 opening quote after a full stop": lambda m: setattr(m, "_starts_sentence", lambda pieces, slot: (lambda b: not b or bool([x for x in m.SENTENCE_END.finditer(b)]) and [x for x in m.SENTENCE_END.finditer(b)][-1].end() == len(b))("".join(p if isinstance(p, str) else "x" for p in pieces[:[i for i, p in enumerate(pieces) if p is slot][0]]).rstrip())),
    # Slots in claims (E34); E19 and E25 are retired by E33
    "E28 claim rendering": lambda m: setattr(m, "_claim_rendering_errs", lambda text, rendered: []),
    "E29 claim prose checks": lambda m: setattr(m, "_claim_prose_errs", lambda t, pieces, law: []),
    "E29 claim whole-render": lambda m: setattr(m, "_claim_span_errs", lambda text, spans: []),
    "E30 claim slots own provision": lambda m: setattr(m, "_claim_own_provision", lambda slots, cite: []),
    # Fail-closed round 3 (E26)
    "E23 whitespace separates slots": lambda m: setattr(m, "_slots_separated", lambda gap: True),
    "E24 one slot per figure word": lambda m: setattr(m, "_in_one_span", lambda owners: True),
    "E10 ASCII digits in values": lambda m: setattr(m, "PERIOD_VALUE", re.compile(m.PERIOD_VALUE.pattern)),
    "E2 ASCII slot targets": lambda m: setattr(m, "TARGET", re.compile(m.TARGET.pattern)),
    # Whole-render check (E21)
    "E16/E17 whole-render boundary check": lambda m: setattr(m, "check_rendered_spans", lambda text, spans: []),
    "E20 checked fields only": lambda m: setattr(m, "check_fields", lambda e: []),
    "E18 May before a number word": lambda m: setattr(m, "_number_after_may", lambda w: w in {"first", "second", "third"}),
    # Round 3 review
    "E5 bracket after a slot": lambda m: setattr(m, "check_slot_suffix", lambda t: []),
    # Round 2 review
    "E9 commencement quote only": lambda m: setattr(m, "_named_in_quotes", _any_reference_in_quotes),
    "E7 lowercase may as a month": lambda m: setattr(m, "_MAY_AS_MONTH", NEVER),
    "E10 single-id reference": lambda m: setattr(m, "_sentences", lambda pieces: [[p for p in pieces if isinstance(p, dict)]]),
    "E5 attached part marker": lambda m: setattr(m, "PART_MARKER", re.compile(r"(?<![A-Za-z])\(\s*(?:[a-z]{1,2}|[ivxlcdm]{1,6}|[IVXLCDM]{1,6})\s*\)")),
}


def _positional_restore(e, v2row):
    """The round 2 code: originals put back by position (F12)."""
    for cl, x in zip(e.get("claims") or [], (v2row or {}).get("claims_v2") or []):
        cl["text"] = x["text"] if isinstance(x, dict) else x
    return []


CONVERTER_MUTANTS = {
    "F12 restore by cite and quote": lambda m: setattr(m, "restore_originals", _positional_restore),
    "F12 leftover originals reported": lambda m: setattr(m, "restore_originals", (lambda f: lambda e, v: [
        p for p in f(e, v) if "match no claim" not in p])(m.restore_originals)),
    "E39 no write on UNRESOLVED": lambda m: setattr(m, "blocks_write", lambda r, p, mo: p > 0 or mo > 0),
    "E50 no write on a failing row (A2)": lambda m: setattr(m, "blocks_write", lambda r, p, mo: r > 0 or mo > 0),
    "E50 no write without a saved original (P1)": lambda m: setattr(m, "_has_saved_original", lambda e, v: True),
    "E40 converter empty batch": lambda m: setattr(m, "_rows", lambda path: [__import__("json").loads(x) for x in open(path) if x.strip()]),
}


def suite_passes(module=None):
    suite = unittest.defaultTestLoader.loadTestsFromModule(module or test_check_examples)
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return result.wasSuccessful(), result.testsRun


def main():
    if not os.path.isdir(test_check_examples.REAL_LAW_DIR):
        sys.exit("Set SETU_LAW_DIR to the law-import folder: without it the real-law tests skip "
                 "and some mutants would survive unseen.")
    ok, n = suite_passes()
    if not ok:
        sys.exit("The unmutated suite fails; fix it before the mutation run.")
    survivors = []
    for name, mutate in MUTANTS.items():
        importlib.reload(c)
        mutate(c)
        passed, _ = suite_passes()
        print(f"{'SURVIVED' if passed else 'killed  '}  {name}")
        if passed:
            survivors.append(name)
    importlib.reload(c)
    for name, mutate in CONVERTER_MUTANTS.items():
        importlib.reload(conv)
        mutate(conv)
        test_convert_to_template.conv = conv
        passed, _ = suite_passes(test_convert_to_template)
        print(f"{'SURVIVED' if passed else 'killed  '}  {name}")
        if passed:
            survivors.append(name)
    importlib.reload(conv)
    total = len(MUTANTS) + len(CONVERTER_MUTANTS)
    print(f"{total - len(survivors)} of {total} mutants killed ({n} tests).")
    sys.exit(1 if survivors else 0)


if __name__ == "__main__":
    main()
