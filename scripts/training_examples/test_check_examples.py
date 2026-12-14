"""Tests for the structured-answer checker (option C, evals E1-E15).

Run: python3 -m unittest scripts/training_examples/test_check_examples.py -v
Each test class names the eval in EVALS-structured-answers.md it covers.
"""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import check_examples as c  # noqa: E402

AS_OF = "2026-11-27"

LAW = {
    "act-s2": {"id": "act-s2", "citation": "Section 2", "number": "2",
               "text": "2. In this Act,— (j) “Data Principal” means the individual to whom the personal data relates",
               "in_force": [{"provision": "section 2", "from": "2025-11-13"}]},
    "act-s6": {"id": "act-s6", "citation": "Section 6", "number": "6",
               "text": "6. (1) The consent given by the Data Principal shall be free, specific, informed, unconditional and unambiguous\n"
                       "(9) Every Consent Manager shall be registered with the Board in such manner",
               "in_force": [{"provision": "section 6(1)-(8), (10)", "from": "2027-05-13"},
                            {"provision": "section 6(9)", "from": "2026-11-13"}]},
    "act-s8": {"id": "act-s8", "citation": "Section 8", "number": "8",
               "text": "8. (6) In the event of a personal data breach, the Data Fiduciary shall give the Board and each "
                       "affected Data Principal, intimation of such breach in such form and manner as may be prescribed.",
               "in_force": [{"provision": "section 8", "from": "2027-05-13"}]},
    "act-schedule": {"id": "act-schedule", "citation": "Schedule", "number": None,
                     "text": "1. Breach in observing the obligation to take reasonable security safeguards. "
                             "May extend to two hundred and fifty crore rupees. 2. Breach of any other provision. "
                             "May extend to ten thousand rupees.",
                     "in_force": [{"provision": "Schedule (applied through section 33)", "from": "2027-05-13"}]},
    "rules-r7": {"id": "rules-r7", "citation": "Rule 7", "number": "7",
                 "text": "7. (1) On becoming aware of any personal data breach, the Data Fiduciary shall intimate to the Board\n"
                         "(2) The Data Fiduciary shall also intimate to the Board,—\n"
                         "(b) within seventy-two hours of becoming aware of the breach, or within such longer period as the Board may allow",
                 "in_force": [{"provision": "rule 7", "from": "2027-05-13"}]},
    "rules-r8": {"id": "rules-r8", "citation": "Rule 8", "number": "8",
                 "text": "8. (3) A Data Fiduciary shall retain such personal data and logs for a minimum period of one year",
                 "in_force": [{"provision": "rule 8", "from": "2027-05-13"}]},
    "rules-sch3": {"id": "rules-sch3", "citation": "Third Schedule", "number": None,
                   "text": "Such class of Data Fiduciaries as an e-commerce entity having not less than two crore registered users in India",
                   "in_force": [{"provision": "Third Schedule (applies through rule 8(1))", "from": "2027-05-13"}]},
}
NOTES = {"gsr-843e-2025": {"citation": "G.S.R. 843(E)", "date": "2025-11-13"},
         "gsr-846e-2025": {"citation": "G.S.R. 846(E)", "date": "2025-11-13"}}

Q8 = "the Data Fiduciary shall give the Board and each affected Data Principal, intimation of such breach"
Q7 = "within seventy-two hours of becoming aware of the breach"
QSCH = "May extend to two hundred and fifty crore rupees"
QSCH2 = "Breach of any other provision. May extend to ten thousand rupees"
Q83 = "retain such personal data and logs for a minimum period of one year"
QSC3 = "an e-commerce entity having not less than two crore registered users in India"
Q69 = "Every Consent Manager shall be registered with the Board"
Q61 = "The consent given by the Data Principal shall be free, specific, informed"
Q2 = "means the individual to whom the personal data relates"

CL = {"act-s8": Q8, "rules-r7": Q7, "act-schedule": QSCH, "rules-r8": Q83, "rules-sch3": QSC3, "act-s2": Q2}


def claim(cite, quote=None, **kw):
    d = {"text": "x", "cite": cite, "quote": quote or CL[cite]}
    d.update(kw)
    return d


def ex(template, claims=None, answer=None, raw_claims=False, **kw):
    """An example whose answer is the rendering of its template (unless answer is given).
    Each claim's `text` is taken as its text_template and rendered (E28), unless the claim
    already has a text_template or raw_claims is set."""
    claims = [claim("act-s8")] if claims is None else claims
    if not raw_claims:
        claims = [dict(cl) for cl in claims]
        for cl in claims:
            if "text_template" not in cl:
                cl["text_template"] = cl.get("text", "x")
                cl["text"] = c.render(c.parse_template(cl["text_template"])[0], LAW)
    e = {"id": "E-001", "question": "q", "kind": "who", "reader": "business", "lane": "law_answers",
         "provisions": sorted({x["cite"] for x in claims}), "answer_template": template, "claims": claims}
    if answer is None:
        answer = c.render(c.parse_template(template)[0], LAW)
    e["answer"] = answer
    e.update(kw)
    return e


def run(e, as_of=AS_OF):
    return c.check(e, LAW, as_of=as_of)


GOOD = "From {date:act-s8}, tell the Board and every affected person {ref:act-s8}."


class Base(unittest.TestCase):
    def setUp(self):
        c.KNOWN_NOTIFICATIONS.clear()
        c.KNOWN_NOTIFICATIONS.update(NOTES)

    def ok(self, e, as_of=AS_OF):
        self.assertEqual(run(e, as_of), [], e["answer_template"])

    def bad(self, e, needle=None, as_of=AS_OF):
        errs = run(e, as_of)
        self.assertTrue(errs, e.get("answer_template"))
        if needle:
            self.assertTrue(any(needle in x for x in errs), (needle, errs))


class TestE1Format(Base):
    def test_good_example_passes(self):
        self.ok(ex(GOOD))

    def test_missing_template_fails(self):
        e = ex(GOOD)
        del e["answer_template"]
        self.bad(e, "no answer_template")
        self.bad(ex("   "), "no answer_template")

    def test_answer_must_be_the_rendering(self):
        self.bad(ex(GOOD, answer="From 13 May 2027, tell the Board within 48 hours (Section 8)."), "rendered")
        self.bad(ex(GOOD, answer=""), "rendered")

    def test_rendering(self):
        cases = {
            "{ref:act-s8}": "(Section 8)",
            "{ref:act-s8#6}": "(Section 8(6))",
            "{ref:rules-r7#2(b)}": "(Rule 7(2)(b))",
            "{ref:rules-r8,rules-sch3}": "(Rule 8, Third Schedule)",
            "{ref:act-schedule}": "(The Schedule)",
            "{name:act-s8} applies": "Section 8 applies",
            "under {name:act-schedule}": "under the Schedule",
            "{period:rules-r7|72 hours}": "72 hours",
            "{amount:act-schedule|₹250 crore}": "₹250 crore",
            "{count:rules-sch3|2 crore}": "2 crore",
            "{date:act-s8}": "13 May 2027",
            "{date:act-s6#9}": "13 November 2026",
            "{date:act-s6#1}": "13 May 2027",
            "{notification:gsr-843e-2025}": "G.S.R. 843(E)",
            "{notified:gsr-843e-2025}": "13 November 2025",
        }
        for t, want in cases.items():
            self.assertEqual(c.render(c.parse_template(t)[0], LAW), want, t)


class TestE2Malformed(Base):
    def test_malformed_slots_fail(self):
        for t in ("{foo:act-s8} tell the Board.", "Tell the Board {ref:}.", "Tell the Board {ref:Act S8}.",
                  "Tell the Board {ref:act-s8.", "Tell the Board ref:act-s8}.", "Tell {ref:{ref:act-s8}}.",
                  "Report within {period:rules-r7}.", "From {date:act-s8|13 May 2027}, tell the Board.",
                  "Tell the Board {refact-s8}.", "See {notification:gsr-843e-2025#1}.",
                  "Report within {period:rules-r7#2|72 hours}."):
            self.bad(ex(t, answer="x"), None)

    def test_error_names_the_problem(self):
        self.bad(ex("{foo:act-s8} x", answer="x"), "unknown slot type")
        self.bad(ex("Tell the Board {ref:act-s8.", answer="x"), "brace")


class TestE3Digits(Base):
    def test_any_digit_in_prose_fails(self):
        for d in ("72", "７２", "⁴⁸", "४८", "٤٨", "Ⅻ"):
            self.bad(ex(f"From {{date:act-s8}}, report within {d} {{ref:act-s8}}."), "figures may only enter through a slot")


class TestE4Characters(Base):
    def test_characters_outside_the_allowlist_fail(self):
        for ch in ("₹", "$", "%", "§", "​", " ", "е", "द", "/", "&", "*", "\n"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board{ch}now {{ref:act-s8}}."), "prose has")

    def test_allowed_punctuation_passes(self):
        self.ok(ex("From {date:act-s8}: tell the Board’s “team” — fast; why? now! (yes) - ‘ok’ – \"fine\" {ref:act-s8}."))


PEER_ROUND_3 = [
    "do hafte", "das hours", "chaubis ghanton", "das rupaiye", "pandrah laakh", "fourty-eight hours",
    "sevnty-two hours", "seventytwo hours", "within X days", "Section X", "one lac", "one cr", "one bn",
    "one arab", "one grand", "section one", "sub-rule (ix) of Rule seven", "clause (z) of Rule seven",
]


class TestE5UnitAndReferenceWords(Base):
    def t(self, words):
        return ex(f"From {{date:act-s8}}, tell the Board {words} {{ref:act-s8}}.")

    def test_peer_round_three_inputs_fail(self):
        for w in PEER_ROUND_3:
            self.bad(self.t(w))

    def test_each_word_group_fails(self):
        for w in ("within the hour", "in minutes", "by the fortnight", "each quarter", "per annum", "a decade",
                  "monthly", "in rupees", "Rs", "INR", "paise", "crores", "lakhs", "karod", "hazaar", "millions",
                  "bn", "USD", "euros", "pounds", "percent", "per cent", "per-cent", "the percentage",
                  "the section", "SECTIONS", "the subsection", "as a rule", "the sub-rule", "the clause",
                  "the schedules", "the article", "the regulation", "a chapter", "the paragraph", "para",
                  "the item", "the entries", "Part A", "Part IV", "part (b)", "ghante", "din", "mahine", "saal",
                  "varsh", "baras", "rupaye", "the year's end", "the sub-clause"):
            self.bad(self.t(w), "prose has")

    def test_the_rules_and_ordinary_words_pass(self):
        for w in ("under the Rules", "under the DPDP Rules", "today", "on Monday", "partly,", "first",
                  "the second step", "part of the design"):   # E53 v2
            self.ok(self.t(w))


class TestE6Misspellings(Base):
    def test_one_letter_off_fails(self):
        for w in ("hourss", "yeras", "secton", "sectoin", "schedle", "monthss", "minuts", "crorre"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board within {w} {{ref:act-s8}}."), "one letter away")

    def test_real_words_and_short_words_are_exempt(self):
        for w in ("cause", "causes", "scheduled", "ruled", "sentry"):
            self.ok(ex(f"From {{date:act-s8}}, tell the Board of the {w} {{ref:act-s8}}."))


class TestE7NumberWords(Base):
    def test_number_words_fail(self):
        for w in ("two", "seventy-two", "seventytwo", "twenty", "a dozen", "half", "twice", "zero",
                  "ek", "das", "pandrah", "chaubis", "dhai", "XLVIII", "hundreds of"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board {w} times {{ref:act-s8}}."), "prose has")

    def test_one_passes(self):
        self.ok(ex("From {date:act-s8}, this is one of the duties: tell the Board {ref:act-s8}."))


class TestE8FixedNames(Base):
    def test_fixed_names_pass(self):
        for n in ("the DPDP Act", "the DPDP Rules", "the Act", "the Rules", "the Act and Rules",
                  "the Data Protection Board"):
            self.ok(ex(f"From {{date:act-s8}}, {n} says tell the Board {{ref:act-s8}}."))


class TestE9RefSlots(Base):
    def test_unknown_id_fails(self):
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8,act-s99}."), "unknown provision")

    def test_part_must_exist(self):
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8#9}."), "no part")
        self.bad(ex("From {date:rules-r7}, report {ref:rules-r7#2(e)}.", [claim("rules-r7")]), "no part")
        self.bad(ex("Pay up to {amount:act-schedule|₹250 crore} {ref:act-schedule#1}, from {date:act-schedule}.",
                    [claim("act-schedule")]), "no numbered parts")
        self.ok(ex("From {date:rules-r7}, report {ref:rules-r7#2(b)}.", [claim("rules-r7")]))

    def test_a_claim_with_a_quote_must_cite_it(self):
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8} {ref:rules-r7}."), "no claim with a quote cites rules-r7")
        self.bad(ex("Section {name:rules-r7} x"), "no claim")
        broken = claim("rules-r7", quote="within forty-eight hours of becoming aware of the breach")
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8} {ref:rules-r7}.", [claim("act-s8"), broken]),
                 "no claim with a quote cites rules-r7")

    def test_date_slot_needs_a_known_provision(self):
        self.ok(ex("From {date:rules-r7,act-s8}, tell the Board {ref:act-s8} {ref:rules-r7}.", [claim("act-s8"), claim("rules-r7")]))
        self.bad(ex("From {date:act-s8,act-s99}, tell the Board {ref:act-s8}."), "unknown provision")


class TestE10FigureSlots(Base):
    def r7(self, t):
        return ex("From {date:rules-r7}, " + t + " {ref:rules-r7}.", [claim("rules-r7")])

    def sch(self, t, claims=None):
        return ex("From {date:act-schedule}, " + t + " {ref:act-schedule}.", claims or [claim("act-schedule")])

    def test_quoted_figures_pass(self):
        self.ok(self.r7("report within {period:rules-r7|72 hours}"))
        self.ok(self.r7("report within {period:rules-r7|seventy-two hours}"))
        self.ok(self.sch("pay up to {amount:act-schedule|₹250 crore}"))
        self.ok(self.sch("pay up to {amount:act-schedule|₹10,000}", [claim("act-schedule", QSCH2)]))
        self.ok(ex("From {date:rules-r8}, keep logs for {period:rules-r8|one year} {ref:rules-r8}.", [claim("rules-r8")]))
        self.ok(ex("From {date:rules-sch3}, sites with {count:rules-sch3|2 crore} users {ref:rules-sch3}.",
                   [claim("rules-sch3")]))

    def test_unquoted_figures_fail(self):
        self.bad(self.r7("report within {period:rules-r7|48 hours}"), "no quote")
        self.bad(self.r7("report within {period:rules-r7|72 days}"), "no quote")
        self.bad(self.sch("pay up to {amount:act-schedule|₹200 crore}"), "no quote")
        self.bad(self.sch("pay up to {amount:act-schedule|₹50 crore}"), "no quote")
        self.bad(self.sch("pay up to {amount:act-schedule|₹250 lakh}"), "no quote")
        self.bad(ex("From {date:rules-sch3}, sites with {count:rules-sch3|3 crore} users {ref:rules-sch3}.",
                    [claim("rules-sch3")]), "no quote")

    def test_figure_must_come_from_that_provision(self):
        e = ex("From {date:act-s8}, tell the Board within {period:act-s8|72 hours} {ref:act-s8} {ref:rules-r7}.",
               [claim("act-s8"), claim("rules-r7")])
        self.bad(e, "no quote of a claim citing act-s8")

    def test_values_must_parse(self):
        for v in ("72 hrs", "72-hour", "about 72 hours", "₹ 250 crore", "Rs 250 crore", "₹250 crores", "250 crore"):
            self.bad(self.r7(f"report within {{period:rules-r7|{v}}}"))
            self.bad(self.sch(f"pay {{amount:act-schedule|{v}}}"))
        self.bad(self.r7("report within {period:act-s99|72 hours}"), "unknown provision")


class TestE11StartDates(Base):
    def test_pending_provision_needs_a_date_slot(self):
        self.bad(ex("Tell the Board {ref:act-s8}."), "needs a {date:act-s8} slot")

    def test_date_slot_for_another_provision_does_not_count(self):
        e = ex("From {date:rules-r7}, tell the Board {ref:act-s8} {ref:rules-r7}.", [claim("act-s8"), claim("rules-r7")])
        self.bad(e, "needs a {date:act-s8} slot")

    def test_in_force_already_needs_nothing(self):
        self.ok(ex("Tell the Board {ref:act-s8}."), as_of="2027-06-01")
        self.ok(ex("A Data Principal is the person the data is about {ref:act-s2}.", [claim("act-s2")]))

    def test_example_cannot_set_its_own_date(self):
        self.bad(ex("Tell the Board {ref:act-s8}.", as_of="2030-01-01"))

    def test_one_slot_can_date_several_provisions(self):
        e = ex("From {date:act-s8,rules-r7}, tell the Board {ref:act-s8} {ref:rules-r7}.", [claim("act-s8"), claim("rules-r7")])
        self.assertEqual(e["answer"], "From 13 May 2027, tell the Board (Section 8) (Rule 7).")
        self.ok(e)

    def test_several_provisions_in_one_slot_must_share_a_date(self):
        e = ex("Since {date:act-s8,act-s6#9}, tell the Board {ref:act-s8}.", answer="x")
        self.bad(e, "different dates")

    def test_multi_date_provision_needs_the_part(self):
        e = ex("From {date:act-s6}, use one {ref:act-s6}.", [claim("act-s6", Q61)])
        self.bad(e, "more than one start date")
        self.ok(ex("From {date:act-s6#1}, consent must be free {ref:act-s6}.", [claim("act-s6", Q61)]))

    def test_applies_from_names_the_part_in_force(self):
        e = ex("Consent Managers register with the Board, since {date:act-s6#9} {ref:act-s6}.",
               [claim("act-s6", Q69, applies_from="2026-11-13")])
        self.ok(e)
        e = ex("Consent Managers register with the Board {ref:act-s6}.", [claim("act-s6", Q69)])
        self.bad(e, "needs a {date:act-s6} slot")

    def test_applies_from_must_match_the_quoted_part(self):
        e = ex("Consent is free {ref:act-s6}.", [claim("act-s6", Q61, applies_from="2026-11-13")])
        self.bad(e, "applies_from")

    def test_date_slot_part_without_a_start_date_fails(self):
        self.bad(ex("From {date:act-s6#11}, tell {ref:act-s6}.", [claim("act-s6", Q61)]))


class TestE12Notifications(Base):
    def test_unknown_notification_fails(self):
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8} ({notification:gsr-999e-2025})."), "unknown notification")
        self.bad(ex("From {date:act-s8}, tell the Board {ref:act-s8}, notified {notified:gsr-999e-2025}."), "unknown notification")

    def test_known_notification_passes(self):
        self.ok(ex("From {date:act-s8}, tell the Board {ref:act-s8} ({notification:gsr-843e-2025}, {notified:gsr-843e-2025})."))


class TestE13Quotes(Base):
    def q(self, quote):
        return ex(GOOD, [claim("act-s8", quote)])

    def test_quote_rules(self):
        self.bad(self.q("the Data Fiduciary shall inform the Board within seventy two hours"), "not found")
        self.bad(self.q("the Data Fiduciary shall … intimation of such breach"), "elision")
        self.bad(self.q("the Data Fiduciary shall"), "6 words")
        self.bad(self.q(Q8.upper()), "not found")
        self.bad(self.q("he Data Fiduciary shall give the Board and each affected"), "mid-word")
        self.ok(self.q(Q8.replace(" ", "  \n")))

    def test_unknown_cite_fails(self):
        self.bad(ex(GOOD, [claim("act-s8"), {"text": "x", "cite": "act-s99", "quote": Q8}]), "unknown provision")

    def test_number_phrase_may_not_be_cut(self):
        e = ex("From {date:rules-r7}, report within {period:rules-r7|2 hours} {ref:rules-r7}.",
               [claim("rules-r7", "two hours of becoming aware of the breach")])
        self.bad(e)

    def test_claim_text_amount_must_be_in_its_quote(self):
        e = ex("From {date:act-schedule}, pay up to {amount:act-schedule|₹250 crore} {ref:act-schedule}.",
               [claim("act-schedule", text="Up to {amount:act-schedule|₹300 crore}.")])
        self.bad(e, "no quote")


class TestE13LabelsLanes(Base):
    def test_bad_labels_fail(self):
        errs = run(ex(GOOD, kind="whom", reader="lawyer", lane="maybe"))
        self.assertEqual(len([x for x in errs if "label" in x]), 3)

    def test_law_answers_needs_a_claim(self):
        self.bad(ex("Tell the Board.", []), "needs at least one")

    def test_refusal_lanes(self):
        self.bad(ex("Yes, you can.", [], lane="law_silent"), "say plainly")
        self.ok(ex("The DPDP Act and Rules do not set up any certificate.", [], lane="law_silent"))
        self.bad(ex("The DPDP Act does not say so, but you must delete it.", [], lane="law_silent"), "must")
        for a in ("Get legal advice before you use it.", "This needs a lawyer.", "Check your setup with a lawyer.",
                  "A lawyer can check your case.", "I cannot answer outside the law."):
            self.ok(ex(a, [], lane="needs_lawyer"))
        self.bad(ex("It depends on many things.", [], lane="needs_lawyer"))

    def test_refusal_checked_on_the_rendering(self):
        self.bad(ex("It depends {ref:act-s8}, from {date:act-s8}.", lane="needs_lawyer"), "say plainly")

    def test_comparison_needs_quotes(self):
        self.bad(ex("You must report breaches quickly.", [], lane="comparison"))

    def test_invented_and_wrong_names_fail(self):
        for a in ("File a Data Personal Breach Inquiry", "The Data Protection Act requires it",
                  "The Commissioner decides", "The Indian Data Protection Rules require it"):
            self.bad(ex("From {date:act-s8}, " + a + " {ref:act-s8}."), "not in the law text")


class TestAsOf(Base):
    def test_bad_dates_are_refused(self):
        for bad in ("27-11-2026", "2026/11/27", "tomorrow", "2026-13-01", ""):
            with self.assertRaises((SystemExit, ValueError), msg=bad):
                c.check(ex(GOOD), LAW, as_of=bad)

    def test_cli_refuses_bad_date(self):
        res = subprocess.run([sys.executable, c.__file__, "--law", ".", "--as-of", "27-11-2026", "x.jsonl"],
                             capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("YYYY-MM-DD", res.stderr + res.stdout)
        self.assertNotIn("Traceback", res.stderr)


# Every wording a reviewer found against the free-text checker (PR #17, rounds 1-3 and F13).
# With citations moved into slots, the wording left in the prose must still fail.
OLD_BYPASSES = [
    "The fine is ₹300 crores", "The fine is Rs. 300 crores", "The fine is ₹5 lakhs", "A 300-crore fine applies",
    "The fine is 10,000 rupees", "The fine is $30 million", "The fine is INR 250 crore", "The fine is 250 crore",
    "Report within 72 hrs", "Report within 72h", "Report within 30 working days", "Report within seven business days",
    "Report within 90 minutes", "Report within a fortnight", "Send the 72-hour report",
    "Tell the Board u/s 8", "Tell the Board under s 8", "Report under r 7", "Tell the Board under §8",
    "Read Section 8 read with 7", "See Sections 8 through 12", "See Sections 8—12", "Tell the Board (Sec. 8)",
    "See the fourth schedule", "See Schedule I", "See the schedules",
    "It was uploaded on 14 November", "The Act has 44 sections", "It is the 45th section",
    "Under s. 9 you must tell", "Per sec 9 you must tell", "See r. 7 too", "Rule7 applies", "Section 8A applies",
    "Send the 48-hour report", "Report within a week", "A 16-year-old is a child", "Tell the Board (Section 8 (15))",
    "pay four per cent of turnover", "pay 4% of turnover", "pay a crore", "pay one and a half crore",
    "pay a trillion", "report by the fifth day", "report within a dozen days", "report within a couple of days",
    "report within five full calendar days", "report within ⁴⁸ hours", "report within ７２ hours",
    "forty-eight at the latest", "report on day five", "report within two nights", "report within two weekends",
    "report within XLVIII hours", "fines run to tens of millions",
    "pay दो सौ पचास करोड़ रुपये", "report within बहत्तर घंटे", "pay dhai sau karod rupaye",
    "pay pachas hazaar rupaye", "report within bahattar ghante", "report within do din",
    "report within teen mahine", "keep it for ek saal", "pay dedh lakh", "pay sawa crore",
    "report within sevеnty-two hours", "report within s​eventy-two hours", "report within seventy‑two hours",
    "report within 72 hours", "under the DPDP Rules 2025",
]


class TestOldBypassesStillFail(Base):
    def test_each_old_bypass_fails_in_prose(self):
        for w in OLD_BYPASSES:
            self.bad(ex("From {date:rules-r7}, " + w + " {ref:rules-r7}.", [claim("rules-r7")]))


class TestReview1Fake(Base):
    """PR review round 1 of 1b85826: false passes reproduced on the test law."""

    def test_no_part_marker_in_prose(self):
        for t in ("A Data Principal is defined in {name:act-s2}(q) of the Act.",
                  "A Data Principal is defined in {name:act-s2}(zz).",
                  "See cl. (z) of {name:act-s2}.", "See sec of {name:act-s2}.", "See sch {name:act-s2}."):
            self.bad(ex(t, [claim("act-s2")]), "prose has")

    def test_month_names_and_high_ordinals_fail(self):
        for w in ("in January", "on the fourteenth of", "by the thirtieth", "in mid-May", "each September"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board {w} {{ref:act-s8}}."), "prose has")
        self.ok(ex("May the Board ask? From {date:act-s8}, it may {ref:act-s8}."))
        self.ok(ex("From {date:act-s8}, first, second and third steps follow {ref:act-s8}."))

    def test_amount_needs_rupees_and_count_needs_no_rupees(self):
        self.bad(ex("From {date:rules-sch3}, fines up to {amount:rules-sch3|₹2 crore} {ref:rules-sch3}.",
                    [claim("rules-sch3")]), "no quote")
        self.bad(ex("From {date:act-schedule}, a site with {count:act-schedule|250 crore} users {ref:act-schedule}.",
                    [claim("act-schedule")]), "no quote")

    def test_figure_needs_a_reference_to_its_provision_in_the_sentence(self):
        e = ex("From {date:rules-r7}, tell the Board within {period:rules-r7|72 hours} {ref:act-s2}.",
               [claim("rules-r7"), claim("act-s2")])
        self.bad(e, "same sentence")
        e = ex("From {date:rules-r7}, report within {period:rules-r7|72 hours}. See {name:rules-r7}.", [claim("rules-r7")])
        self.bad(e, "same sentence")

    def test_date_slot_needs_a_cited_or_quoted_provision(self):
        e = ex("The Act does not say. The Board starts work on {date:act-s8}. Ask a lawyer.", [], lane="needs_lawyer")
        self.bad(e, "not cited")
        named = {"text": "x", "text_template": "x", "cite": "rules-r1",
                 "quote": "Rules 3, 5 to 16, 22 and 23 shall come into force"}
        law = dict(LAW, **{"rules-r1": {"id": "rules-r1", "citation": "Rule 1", "number": "1",
                                        "text": "1. (4) Rules 3, 5 to 16, 22 and 23 shall come into force eighteen months after",
                                        "in_force": [{"provision": "rule 1", "from": "2025-11-13"}]},
                           "rules-r9": {"id": "rules-r9", "citation": "Rule 9", "number": "9", "text": "9. x",
                                        "in_force": [{"provision": "rule 9", "from": "2027-05-13"}]},
                           "rules-r4": {"id": "rules-r4", "citation": "Rule 4", "number": "4", "text": "4. x",
                                        "in_force": [{"provision": "rule 4", "from": "2026-11-13"}]}})
        good = {"id": "X", "question": "q", "kind": "when", "reader": "business", "lane": "law_answers",
                "answer_template": "Most Rules start on {date:rules-r9} {ref:rules-r1}.",
                "answer": "Most Rules start on 13 May 2027 (Rule 1).", "claims": [named]}
        self.assertEqual(c.check(good, law, as_of=AS_OF), [])
        good["answer_template"], good["answer"] = "Some start on {date:rules-r4} {ref:rules-r1}.", "Some start on 13 November 2026 (Rule 1)."
        self.assertTrue(any("not cited" in x for x in c.check(good, law, as_of=AS_OF)))

    def test_prose_leaks(self):
        for w in ("in Part-A", "in Part one", "in Part (b)", "a twelvemonth", "one la-kh", "seventy-two-hours",
                  "within seventytwohours", "a tenyear wait"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board {w} {{ref:act-s8}}."), "prose has")
        # E36: "in part a matter" is read as a part reference now (fail closed).
        self.bad(ex("From {date:act-s8}, consent is in part a matter of design {ref:act-s8}."), "prose has")
        for w in ("annul", "scheduler"):
            self.ok(ex(f"From {{date:act-s8}}, the Board may {w} it {{ref:act-s8}}."))

    def test_figure_values_must_be_canonical(self):
        for v in ("₹2,50 crore", "₹25,0 crore", "₹2,500,000"):
            self.bad(ex("From {date:act-schedule}, pay {amount:act-schedule|" + v + "} {ref:act-schedule}.",
                        [claim("act-schedule")]), "house form")
        for v in ("seventy and two hours", "Seventy-Two hours", "seventy two hours", "seventytwo hours",
                  "two-seventy hours", "72 hour", "one years"):
            self.bad(ex("From {date:rules-r7}, report within {period:rules-r7|" + v + "} {ref:rules-r7}.",
                        [claim("rules-r7")]), "house form")
        self.ok(ex("From {date:act-schedule}, pay {amount:act-schedule|₹10,000} {ref:act-schedule}.",
                   [claim("act-schedule", QSCH2)]))

    def test_value_slots_take_no_part(self):
        self.bad(ex("Report within {period:rules-r7#2|72 hours}.", answer="x"), "takes no part")

    def test_quote_may_not_start_or_end_inside_a_number(self):
        start = claim("act-schedule", "fifty crore rupees. 2. Breach of any other provision")
        self.bad(ex("From {date:act-schedule}, pay up to {amount:act-schedule|₹50 crore} {ref:act-schedule}.", [start]),
                 "mid-word")
        end = claim("act-schedule", "reasonable security safeguards. May extend to two")
        self.bad(ex("From {date:act-schedule}, keep safeguards {ref:act-schedule}.", [end]), "mid-word")


class TestReview2Fake(Base):
    """PR review round 2 of 20f5713."""

    def test_part_may_not_skip_a_numbered_level(self):
        self.bad(ex("From {date:rules-r7}, report {ref:rules-r7#b}.", [claim("rules-r7")]), "no part")
        self.ok(ex("From {date:rules-r7}, report {ref:rules-r7#2(b)}.", [claim("rules-r7")]))

    def test_only_commencement_quotes_name_a_date(self):
        law = dict(LAW)
        law["act-s2"] = dict(LAW["act-s2"], text=LAW["act-s2"]["text"] + " established under section 8 of the Telecom Act")
        e = ex("Rights start {date:act-s8} {ref:act-s2}.",
               [claim("act-s2", "means the individual to whom the personal data relates established under section 8")])
        errs = c.check(e, law, as_of=AS_OF)
        self.assertTrue(any("not cited" in x for x in errs), errs)

    def test_month_names_any_case_and_abbreviations(self):
        for w in ("in november", "in AUGUST", "in mid-Nov", "by Sept", "in may", "since may"):
            self.bad(ex(f"From {{date:act-s8}}, tell the Board {w} {{ref:act-s8}}."), "prose has")

    def test_may_followed_by_an_ordinal_fails(self):
        for t in ("Tell the Board {ref:act-s8} {date:act-s8}. May third was when.",
                  "Tell the Board {ref:act-s8} {date:act-s8}? May first, yes.",
                  "Tell the Board {date:act-s8}. {ref:act-s8} May second it was."):
            self.bad(ex(t), "prose has")
        self.ok(ex("May the Board ask? From {date:act-s8}, it may {ref:act-s8}."))

    def test_figure_needs_its_own_single_reference(self):
        e = ex("From {date:rules-r7}, report within {period:rules-r7|72 hours} {ref:act-s2,rules-r7}.",
               [claim("rules-r7"), claim("act-s2")])
        self.bad(e, "same sentence")

    def test_money_worded_around_the_figure(self):
        self.assertEqual(c.money("a sum of one crore of rupees", False), set())
        self.assertEqual(c.money("a sum of one crore of rupees", True), {(1.0, "crore")})
        self.assertEqual(c.money("rupees two crore", True), {(2.0, "crore")})
        self.assertEqual(c.money("two crore registered users", True), set())

    def test_house_text_with_brackets_and_letters(self):
        for t in ("From {date:act-s8}, firms in Europe (EU) must also tell the Board {ref:act-s8}.",
                  "From {date:act-s8}, the person(s) affected must be told {ref:act-s8}.",
                  "From {date:act-s8}, R and D teams must tell the Board {ref:act-s8}."):
            self.ok(ex(t))
        for t in ("From {date:act-s8}, see the Act(q) {ref:act-s8}.", "From {date:act-s8}, see (IV) {ref:act-s8}."):
            self.bad(ex(t), "prose has")


class TestReview3Fake(Base):
    """PR review round 3 of 25bbad6."""

    def test_no_bracket_right_after_a_slot(self):
        for t in ("A Data Principal is defined in {name:act-s2}(F).", "A Data Principal is defined in {name:act-s2} (ZA)."):
            self.bad(ex(t, [claim("act-s2")]), "right after a slot")

    def test_may_before_an_ordinal_is_a_month(self):
        for t in ("Tell the Board {ref:act-s8} {date:act-s8}. May—third was when.",
                  "Tell the Board {ref:act-s8} {date:act-s8}. May, the third.",
                  "Tell the Board may third {ref:act-s8} {date:act-s8}.",
                  "Tell the Board round may third {ref:act-s8} {date:act-s8}."):
            self.bad(ex(t), "month name")


class TestWholeRender(Base):
    """Whole-render check, E16-E20 (approved 2026-11-28)."""

    GLUED = [
        "From {date:rules-r7}, report under {name:rules-r7}A.",
        "From {date:rules-r7}, report under {name:rules-r7}-A.",
        "From {date:rules-r7}, report within l{period:rules-r7|72 hours} {ref:rules-r7}.",
        "From {date:rules-r7}, report within O{period:rules-r7|72 hours} {ref:rules-r7}.",
        "From {date:rules-r7}, within {period:rules-r7|72 hours}{period:rules-r7|72 hours} {ref:rules-r7}.",
        "From {date:rules-r7}x, report {ref:rules-r7}.",
        "From {date:rules-r7}, report within {period:rules-r7|72 hours}-ish {ref:rules-r7}.",
    ]

    def test_text_glued_to_a_slot_fails(self):                              # E16, E17
        for t in self.GLUED:
            self.bad(ex(t, [claim("rules-r7")]), "slot")

    def test_figure_word_outside_a_slot_fails_on_the_rendering(self):       # E16
        errs = c.check_rendered_spans(*c.render_spans(c.parse_template(
            "From {date:rules-r7}, report {ref:rules-r7}.")[0], LAW))
        self.assertEqual(errs, [])
        text, spans = "From 13 May 2027, report within 72 hours (Rule 7).", [(5, 16), (42, 50)]
        self.assertTrue(any("72" in e for e in c.check_rendered_spans(text, spans)))

    def test_clean_answers_still_pass(self):
        self.ok(ex("From {date:rules-r7}: report within {period:rules-r7|72 hours} {ref:rules-r7}.", [claim("rules-r7")]))
        self.ok(ex("Consent Managers register ({name:act-s6}, from {date:act-s6#9}).",
                   [claim("act-s6", Q69, applies_from="2026-11-13")]))

    def test_may_before_a_number_word_is_a_date(self):                      # E18
        for t in ("Tell the Board {ref:act-s8} {date:act-s8}. May one is the date.",
                  "Tell the Board by may one {ref:act-s8} {date:act-s8}.",
                  ):
            self.bad(ex(t), "month name")
        self.bad(ex("Tell the Board {ref:act-s8} {date:act-s8}. May twelve, then."))

    def test_claim_text_is_checked(self):                                   # E19
        bad = [dict(claim("rules-r7"), text="Report within 48 hours under Section 9."),
               dict(claim("rules-r7"), text="Report within 48 hours."),
               dict(claim("rules-r7"), text="Report under Section 9."),
               dict(claim("rules-r7"), text="Report from 13 November 2026."),
               dict(claim("act-schedule"), text="Up to ₹200 crore."),
               dict(claim("rules-sch3"), text="Sites with 3 crore users.")]
        t = {"rules-r7": "From {date:rules-r7}, report {ref:rules-r7}.",
             "act-schedule": "From {date:act-schedule}, pay {ref:act-schedule}.",
             "rules-sch3": "From {date:rules-sch3}, big sites {ref:rules-sch3}."}
        for cl in bad:
            self.bad(ex(t[cl["cite"]], [cl]), "claim 1")
        good = [dict(claim("rules-r7"), text="Report within {period:rules-r7|72 hours} from {date:rules-r7} {ref:rules-r7}."),
                dict(claim("act-schedule"), text="Up to {amount:act-schedule|₹250 crore} {ref:act-schedule}."),
                dict(claim("rules-sch3"), text="Sites with {count:rules-sch3|2 crore} users.")]
        for cl in good:
            self.ok(ex(t[cl["cite"]], [cl]))

    def test_rows_carry_only_checked_fields(self):                          # E20
        e = ex(GOOD)
        e["answer_v2"] = "From 13 May 2027, tell the Board within 48 hours (Section 8)."
        self.bad(e, "answer_v2")
        e = ex(GOOD, [dict(claim("act-s8"), note="unchecked")])
        self.bad(e, "note")
        e = ex(GOOD, source="map", as_of="2026-11-27", drafted_by="claude", review="pending", version=3,
               provisions=["act-s8"])
        self.ok(e)


SEPARATORS = ["–", "—", ":", ";", ",", ".", "'", "’", "(", ")", "“", "”", "!", "?"]
CLAIM_LEAKS = ["Report in 48 hrs.", "Report under section 9.", "Report under rule 9.", "Rules 7 and 9 apply.",
               "Sec. 9 applies.", "S. 9 applies.", "Schedule III applies.", "From 13 Nov 2026.",
               "From November 13, 2026.", "From 13th November 2026.", "From 2026-11-13.", "From 13 november 2026.",
               "From June 2026.", "Per G.S.R. 999(E).", "Up to 5% of turnover.", "See clause (b).",
               "Report in ७२ hours.", "Report in 7२ hours.", "Up to ₹२५० crore.", "From June.", "Two duties apply."]


class TestFailClosedRound3(Base):
    """Fail-closed round 3, E23-E25 (approved 2026-11-28)."""

    def test_punctuation_does_not_separate_slots(self):                    # E23, E24
        for sep in SEPARATORS:
            self.bad(ex("From {date:rules-r7}, report under {name:rules-r7}" + sep +
                        "{period:rules-r7|72 hours} {ref:rules-r7}.", [claim("rules-r7")]), "slot")
        for sep in ("–", ",", ":"):
            self.bad(ex("From {date:rules-r7}" + sep + "{period:rules-r7|72 hours} {ref:rules-r7}.",
                        [claim("rules-r7")]), "slot")
        self.bad(ex("From {date:rules-r7}, see {ref:rules-r7},{ref:rules-r7}.", [claim("rules-r7")]),
                 "only whitespace separates slots")

    def test_spaced_slots_and_trailing_punctuation_pass(self):
        self.ok(ex("From {date:rules-r7}: report within {period:rules-r7|72 hours} {ref:rules-r7}.", [claim("rules-r7")]))
        self.ok(ex("Report {ref:rules-r7}, from {date:rules-r7}.", [claim("rules-r7")]))

    def test_one_span_rule(self):                                          # E24
        text, spans = "Rule 7–72 hours (Rule 7).", [(0, 6), (7, 15), (16, 24)]
        self.assertTrue(any("one slot" in e for e in c.check_rendered_spans(text, spans)))

    def test_claim_text_is_fail_closed(self):                              # E25
        for t in CLAIM_LEAKS:
            self.bad(ex("From {date:rules-r7}, report {ref:rules-r7}.", [dict(claim("rules-r7"), text=t)]), "claim 1")

    def test_slot_values_take_ascii_digits_only(self):                     # E10 house form, found probing E25
        for v in ("7२ hours", "７２ hours", "७२ hours"):
            self.bad(ex("From {date:rules-r7}, report within {period:rules-r7|" + v + "} {ref:rules-r7}.",
                        [claim("rules-r7")]), "house form")
        for v in ("₹२५० crore", "₹2५0 crore"):
            self.bad(ex("From {date:act-schedule}, pay {amount:act-schedule|" + v + "} {ref:act-schedule}.",
                        [claim("act-schedule")]), "house form")
        self.bad(ex("From {date:rules-sch3}, sites with {count:rules-sch3|२ crore} users {ref:rules-sch3}.",
                    [claim("rules-sch3")]), "house form")

    def test_slot_parts_take_ascii_only(self):
        for part in ("٢(b)", "२(b)", "2(ｂ)"):
            self.bad(ex("From {date:rules-r7}, report {ref:rules-r7#" + part + "}.", [claim("rules-r7")], answer="x"),
                     "malformed target")

    def test_house_claim_text_passes(self):
        for cite, t in (("rules-r7", "Within {period:rules-r7|72 hours} under {name:rules-r7}, from {date:rules-r7}."),
                        ("rules-r7", "Report within {period:rules-r7|seventy-two hours} {ref:rules-r7}."),
                        ("rules-r8", "At least {period:rules-r8|one year} for data and logs."),
                        ("act-schedule", "Up to {amount:act-schedule|₹250 crore} {ref:act-schedule}."),
                        ("rules-sch3", "Sites with {count:rules-sch3|2 crore} users.")):
            tpl = {"rules-r7": "From {date:rules-r7}, report {ref:rules-r7}.",
                   "rules-r8": "From {date:rules-r8}, keep logs {ref:rules-r8}.",
                   "act-schedule": "From {date:act-schedule}, pay {ref:act-schedule}.",
                   "rules-sch3": "From {date:rules-sch3}, big sites {ref:rules-sch3}."}[cite]
            self.ok(ex(tpl, [dict(claim(cite), text=t)]))


class TestClaimTemplates(Base):
    """Slots in claims, E28-E32 (approved 2026-11-28)."""

    T7 = "From {date:rules-r7}, report {ref:rules-r7}."

    def c7(self, text_template, **kw):
        return ex(self.T7, [dict(claim("rules-r7"), text=text_template, **kw)])

    def test_claim_needs_a_template_and_its_rendering(self):               # E28
        self.bad(ex(self.T7, [claim("rules-r7")], raw_claims=True), "text_template")
        self.bad(ex(self.T7, [dict(claim("rules-r7"), text_template="Full report in {period:rules-r7|72 hours}.",
                                   text="Full report in 48 hours.")]), "rendered")
        self.ok(self.c7("Full report in {period:rules-r7|72 hours}."))

    def test_figures_outside_slots_fail_in_claims(self):                   # E29 (F8 and neighbours)
        for t in ("Within 72 hours under Rule 7(9).", "Rule 7(2)(z).", "Rule 7(b).", "Rule 7 (9).",
                  "From 13 May 2027 (Rule 7(9)).", "Under the First Schedule, Part B.", "Third Schedule, Part B.",
                  "7,2 hours.", "7,,2 hours.", "072 hours.", "seventy two hours.", "₹2,50 crore.", "₹0250 crore.",
                  "From 31 February 2027.", "Report in 48 hrs.", "section 9.", "June.", "Two duties."):
            self.bad(self.c7(t), "claim 1")

    def test_prose_only_checks_apply_to_claims(self):                      # E29: fuzzy units, characters
        self.bad(self.c7("Report within the hourss."), "one letter away")
        self.bad(self.c7("Report to the Board & people."), "prose has")

    def test_whole_render_rules_apply_to_claims(self):                     # E29
        for t in ("Within {period:rules-r7|72 hours}x.", "Under {name:rules-r7}A.",
                  "See {name:rules-r7}–{period:rules-r7|72 hours}."):
            self.bad(self.c7(t), "claim 1")

    def test_claim_slots_name_only_their_own_provision(self):              # E30
        for t in ("See {ref:rules-r7#9}.", "See {ref:rules-r7#2(z)}.", "See {ref:rules-r7#b}.",
                  "See {ref:act-s8}.", "Within {period:act-s8|72 hours}.", "See {ref:rules-r7,act-s8}."):
            self.bad(self.c7(t), "claim 1")
        for v in ("7,2 hours", "072 hours", "seventy two hours", "48 hours"):
            self.bad(self.c7("Within {period:rules-r7|" + v + "}."), "claim 1")
        sch = "From {date:act-schedule}, pay {ref:act-schedule}."
        for v in ("₹2,50 crore", "₹0250 crore", "₹200 crore"):
            self.bad(ex(sch, [dict(claim("act-schedule"), text="Up to {amount:act-schedule|" + v + "}.")]), "claim 1")
        self.ok(self.c7("See {ref:rules-r7#2(b)}."))

    def test_schedule_parts_are_separate_provisions(self):                 # E30
        law = dict(LAW)
        law["rules-sch1-a"] = {"id": "rules-sch1-a", "citation": "First Schedule, Part A", "number": None,
                               "text": "Conditions for registration. The applicant is a company incorporated in India",
                               "in_force": [{"provision": "First Schedule", "from": "2026-11-13"}]}
        law["rules-sch1-b"] = dict(law["rules-sch1-a"], id="rules-sch1-b", citation="First Schedule, Part B")
        cl = {"cite": "rules-sch1-a", "quote": "The applicant is a company incorporated in India"}

        def run_sch(tt):
            row = dict(cl, text_template=tt, text=c.render(c.parse_template(tt)[0], law))
            e = {"id": "X", "question": "q", "kind": "who", "reader": "business", "lane": "law_answers",
                 "answer_template": "Consent Managers are Indian companies {ref:rules-sch1-a}.",
                 "answer": "Consent Managers are Indian companies (First Schedule, Part A).", "claims": [row]}
            return c.check(e, law, as_of=AS_OF)
        self.assertTrue(any("claim 1" in x for x in run_sch("Under {name:rules-sch1-b}.")))
        self.assertEqual(run_sch("Under {name:rules-sch1-a}."), [])

    def test_claim_dates_and_notifications(self):                          # E31
        self.ok(self.c7("From {date:rules-r7}."))
        self.bad(self.c7("From {date:act-s8}."), "claim 1")
        self.bad(self.c7("Under {notification:gsr-843e-2025}."), "claim 1")

    def test_sentence_initial_number_word_and_parts_pass(self):            # false fails found by E35
        self.ok(self.c7("{period:rules-r7|Seventy-two hours} for the full report."))
        self.bad(self.c7("{period:rules-r7|Seventy-Two hours} for the full report."), "house form")
        # E36: a bare "parts" is a part reference now (fail closed).
        self.bad(self.c7("Other parts follow."), "claim 1")
        self.bad(ex("From {date:rules-r7}, the Rules come in parts {ref:rules-r7}.", [claim("rules-r7")]), "prose has")

    def test_invalid_dates_fail_without_crashing(self):                    # E32
        for t in ("From 31 February 2027.", "From 30 February 2027 (Rule 7)."):
            self.bad(self.c7(t), "claim 1")
        self.bad(ex("From 31 February 2027, report {ref:rules-r7} {date:rules-r7}.", [claim("rules-r7")]), "prose has")


class TestClaimsRound2(Base):
    """Slots in claims, review round 2 of af56457 (within E29, E30)."""

    T7 = "From {date:rules-r7}, report {ref:rules-r7}."

    def c7(self, tt, **kw):
        return ex(self.T7, [dict(claim("rules-r7"), text=tt, **kw)])

    def test_claim_part_must_hold_its_own_quote(self):                      # E30, F9
        # The test Rule 7's quote sits in (2)(b).
        self.bad(self.c7("See {ref:rules-r7#1}."), "quote")
        for part in ("2", "2(b)"):
            self.ok(self.c7("See {ref:rules-r7#" + part + "}."))
        e = ex("Consent Managers register {ref:act-s6}, since {date:act-s6#9}.",
               [dict(claim("act-s6", Q69, applies_from="2026-11-13"), text="From {date:act-s6#1}, register {ref:act-s6#1}.")])
        self.bad(e, "quote")
        e = ex("Consent Managers register {ref:act-s6}, since {date:act-s6#9}.",
               [dict(claim("act-s6", Q69, applies_from="2026-11-13"), text="Since {date:act-s6#9}, register {ref:act-s6#9}.")])
        self.ok(e)

    def test_lower_case_parts_fail(self):                                   # E29, F10
        for t in ("Under the Rules, part b.", "Part b applies.", "Part ii applies.", "See part z.",
                  "See parts b and z.", "See part iv.", "See Part-b.", "See part B.", "See part (b)."):
            self.bad(self.c7(t), "claim 1")
            self.bad(ex("From {date:rules-r7}, " + t + " {ref:rules-r7}", [claim("rules-r7")]), "prose has")
        self.ok(self.c7("It is part of the design."))                         # E53 v2
        for t in ("It is in part a matter of design.", "Other parts follow.", "Both parts mix."):  # E36
            self.bad(self.c7(t), "claim 1")

    def test_capital_number_word_only_at_sentence_start(self):              # E10 nit
        self.bad(self.c7("Report within {period:rules-r7|Seventy-two hours}."), "house form")
        self.bad(ex("From {date:rules-r7}, report within {period:rules-r7|Seventy-two hours} {ref:rules-r7}.",
                    [claim("rules-r7")]), "house form")
        self.ok(self.c7("{period:rules-r7|Seventy-two hours} for the full report."))
        self.ok(self.c7("Report. {period:rules-r7|Seventy-two hours} at most."))

    def test_claim_prose_has_no_invented_names(self):
        self.bad(self.c7("The Data Protection Authority decides."), "not in the law text")


class TestClaimsRound3(Base):
    """Slots in claims, review round 3 of f8c4a26 (within E29, E30)."""

    T7 = TestClaimsRound2.T7
    c7 = TestClaimsRound2.c7

    BAD = ("See parts a and b.", "See parts a, b.", "See part bb.", "See part aa.", "See part ab.",
           "See part zz.", "See part 'b'.", "See part ‘b’.", 'See part "b".', "See part–b.", "See part—b.",
           "See part:b.", "See part, b.", "See subpart b.", "See sub-part c.", "See schedule-part b.",
           "See part a and b.", "See parts mix and b.", "See Part IV.", "See parts one and two.",
           "See parts a.", "Read parts a to the end.", "See part a.", "See part a, then the rest.",
           "It is in part a.")
    GOOD = ("It is part of the design.", "It is part-time work.",          # E53 v2: only listed phrases
            "Apart from that, nothing.",
            "Its counterpart is the same.")
    # Passed in round 3; E36 fails them closed.
    NOW_BAD = ("It is in part a matter of design.", "Both parts mix.", "We did our part. A notice follows.",
               "It is, in part, a matter of design.", "Take part, as needed.")   # E52: both phrases fail

    def test_part_label_forms_fail_in_claims_and_answers(self):             # E29, F10
        for t in self.BAD:
            self.bad(self.c7(t), "claim 1")
            self.bad(ex("From {date:rules-r7}, " + t + " {ref:rules-r7}", [claim("rules-r7")]), "prose has")

    def test_round_3_english_now_fails_closed(self):                       # E36
        for t in self.NOW_BAD:
            self.bad(self.c7(t), "claim 1")

    def test_ordinary_english_with_part_passes(self):                       # E29, F10
        for t in self.GOOD:
            self.ok(self.c7(t))
            self.ok(ex("From {date:rules-r7}, report {ref:rules-r7}. " + t, [claim("rules-r7")]))

    def test_e_g_is_not_a_sentence_end(self):                               # E10 nit
        self.bad(self.c7("Report e.g. {period:rules-r7|Seventy-two hours} later."), "house form")
        self.bad(self.c7("Report i.e. {period:rules-r7|Seventy-two hours} later."), "house form")

    def test_opening_quote_after_a_full_stop_starts_a_sentence(self):       # E10 nit
        self.ok(self.c7("Report. “{period:rules-r7|Seventy-two hours} at most.”"))
        self.ok(self.c7('Report. "{period:rules-r7|Seventy-two hours} at most."'))

class TestFailClosedPart(Base):
    """E36 to E40: "part" failed closed, the E10 split, empty input (review of 926580b)."""

    T7 = TestClaimsRound2.T7
    c7 = TestClaimsRound2.c7

    BAD = ("Follow part b's duty.", "Follow part B's duty.", "Follow part B’s duty.", "Follow part ii's duty.",
           "Follow parts a's duty.", "Follow part bb's duty.", "See part a to c.", "See part a through c.",
           "See part-a too.", "See part—a too.", "See part: a too.", "Follow part a too.",
           "See part a of the duty.", "See partb.", "See PartB.", "It applies in part b.",
           "Its counter-part is the same.", "It applies in part because of consent.",
           "The particles of it matter.", "Took parts in it.", "It is subparts all the way.",
           "We did our part.", "The parts start in stages.", "It has no part with that number.",
           # E43, F14: the phrase exemptions checked only the word before "part"
           "They take part b.", "Firms take part B duties.", "She took part ii.", "Taking part a is required.",
           "They take part a, b and c.", "It is re-take part b.", "It applies in part, b.", "They take part in b.",
           "It applies in part, bb.", "Firms take part. B duties follow.", "It is a built-in part.",
           "It applies in part, mix.", "They take part in ii.", "They took part, a too.",
           "Firms take part the duties.", "They take part with consent.",
           # E46, E47, E49, F18: still labels after the strict side was eased
           "They take part in (b).", "They take part in a to c.", "They take part in one.",
           "They take part in a.", "It applies in part; ii.", "It applies in part, (b).",
           "It applies in part, — b.", "It is re-take part.", "It applies in part. A to c applies.",
           "It applies in part, I.", "See mid-part b.", "See counter–part b.")   # E43: only " in", a mark or the end may follow
    GOOD = ("It is part-time work.", "Its counterpart is the same.",
            "It is partly done.", "Apart from that, nothing.", "The department decides.",
            "Both parties agree.", "In particular, it applies.",
            # F15 (E49): ordinary English that E36 failed
            "A third-party processor applies.", "A counter-party agrees.", "It is a multi-party deal.",
            "The third-parties agree.", "The particulars of the notice follow.")

    def test_part_words_fail_in_claims_and_answers(self):                   # E36
        for t in self.BAD + TestClaimsRound3.BAD:
            self.bad(self.c7(t), "claim 1")
            self.bad(ex("From {date:rules-r7}, report {ref:rules-r7}. " + t, [claim("rules-r7")]), "prose has")

    def test_fixed_english_passes(self):                                    # E36, E52
        for t in self.GOOD:
            self.ok(self.c7(t))
            self.ok(ex("From {date:rules-r7}, report {ref:rules-r7}. " + t, [claim("rules-r7")]))

    # E52: "take part" and "in part" always fail. The sentences E43, E46 and E47 once let pass
    # (they sat in GOOD before E52) are kept here as accepted strict fails, and every leak the
    # reviews found fails too.
    E52_STRICT = ("It applies in part, because of consent.", "It applies in part; the rest waits.",
                  "It applies only in part.", "They take part in it.", "She took part.", "They take part.",
                  "Take part, as needed.", "They take part in the process.",
                  "They take part in a hearing.", "They take part in one audit.", "They take part in AI work.",
                  "It applies in part, I think.", "They take part. A notice follows.",
                  "It is, in part, a matter of design.", "It applies in part because of consent.",
                  "It applies in part, mix.", "It applies in part", "It applies in part.")
    E52_LEAKS = ("They take part in — b.", "They take part in “b”.", "They take part in: b.",   # F21
                 "They take part in a b.", "They take part in one ii.", "It applies in part, I b.",  # F22
                 "They take part. A B applies.", "They take part in bb.",                          # F23
                 "It applies within part.", "Begin part two.")                                  # PR #26 review

    def test_take_part_and_in_part_always_fail(self):                      # E52
        self.assertTrue(len(self.E52_STRICT) >= 12)
        for t in self.E52_STRICT + self.E52_LEAKS:
            self.bad(self.c7(t), "claim 1")
            self.bad(ex("From {date:rules-r7}, report {ref:rules-r7}. " + t, [claim("rules-r7")]), "prose has")

    def test_part_error_lists_every_allowed_phrase(self):                  # E36, PR #21 N2
        errs = c.check_unit_words("We did our part.")
        self.assertTrue(errs)
        for phrase in ("part of a class", "part of another", "part of the Act", "part of the DPDP Act",
                       "part of the Data Principal", "part of the design", "part-time", "third-party"):  # E53 v2
            self.assertIn(phrase, errs[0])

    def test_accepted_strict_fails(self):                                  # E48
        self.bad(self.c7("The particles of it matter."), "claim 1")

    def test_participate_and_partly_pass(self):                            # E52
        for t in ("They participate in a hearing.", "It applies partly, because of consent.",
                  "It is part of the design.", "Part of a class applies."):        # E53 v2
            self.ok(self.c7(t))

    # E53 v2, E54 v2 (PR #27 review): "part" passes only as the start of one of the exact phrases
    # the batches use, and no label-shaped word may follow the phrase before a slot or sentence end.
    E53_GOOD = ("It is part of a class.", "Part of a class applies.", "It is part of another, and gains a reference.",
                "It is part of the Act, from the date of the notification.", "It is part of the DPDP Act and Rules.",
                "It is part of the Data Principal's notice.", "It is part of the Data Principal’s notice.",
                "It is part of the design.", "It is part of the design. A notice follows.")
    SEPARATORS = ("  ", ", ", "; ", ": ", " '", " \"", " ‘", " “", " — ", " – ", " -", "—", "-")
    E53_BAD = ("It is part of b.", "Parts of b and c apply.", "It is part of iv.", "It is part of the  b.",
               "It is part of the “b”.", "It is part of the, b.", "It is part of the—b.", "It is part of the the b.",
               "It is part of a the iv.", "It is part of the second.", "It is part of it b.",
               "It is part of the said b.", "It is part and parcel of b.",
               "It is part of the Act b.", "It is part of the design, iv.", "It is part of a class “b”.",
               "It is part of another — bb.", "It is part of the Act; b.",
               "It is part of the act.", "It is part of  the Act.", "It is part of a classes.",
               "It is part of the designs.", "It is PART of the Act.",
               # round 2 (F4, security F2): the Act's own labels za and zb, and ob
               "It is part of the Act; zb.", "It is part of the Act, za.", "It is part of the Data Principal za.",
               "Part of the design zb applies.", "It is part of the Act za.", "It is part of the DPDP Act, za, applies.",
               "It is part of the design “zb”.", "Part of a class za applies.", "It is part of another za.",
               "Part of the Data Principal-zb applies.", "It is part of the Act ob.",
               # round 2 (security A3): a full stop with no space after it is not a sentence end
               "It is part of the Act.iv applies.", "It is part of the Act.b", "It is part of the design?zb.")
    E53_STRICT = ("Parts of the notice are late.", "Part of it is late.", "It is part of any civil claim.",
                  "It is part of their duty.", "It is part and parcel of the duty.",
                  "It is part of the Data Protection Board's work.", "It is part of the design a firm uses.",
                  # once GOOD, before E53 v2
                  "Part of it applies.", "Parts of it apply.", "Some parts of it follow.", "It is part of the duty.")

    def _part_bad(self, t):
        errs = c.check_unit_words(t)
        self.assertTrue(errs, t)
        self.assertIn("part of the Data Principal", errs[0], t)

    def test_part_of_takes_only_the_listed_phrases(self):                  # E53 v2, E54 v2
        for t in self.E53_GOOD:
            self.assertEqual(c.check_unit_words(t), [], t)
        for t in self.E53_BAD + self.E53_STRICT:
            self._part_bad(t)

    def test_no_label_after_a_phrase_whatever_the_separator(self):         # E54 v2, PR #27 F1
        for sep in self.SEPARATORS:
            for label in ("b", "iv", "bb", "IV", "za", "zb", "ob"):
                self._part_bad(f"It is part of the Act{sep}{label}.")
        # a slot reads as a space (prose_of), so the word after it is checked
        self._part_bad("It is part of a class   iv.")
        self.assertEqual(c.check_unit_words("It is part of the design. A notice follows."), [])
        self.assertEqual(c.check_unit_words("It is part of the design.” A notice follows."), [])
        self.assertEqual(c.check_unit_words("Is it part of the design? Yes."), [])

    def test_part_of_leaks_fail_in_claims_and_answers(self):               # E53 v2, E54 v2
        for t in self.E53_BAD:
            self.bad(self.c7(t), "claim 1")
            self.bad(ex("From {date:rules-r7}, report {ref:rules-r7}. " + t, [claim("rules-r7")]), "prose has")
        for t in self.E53_GOOD:
            self.ok(self.c7(t))

    def test_old_label_reader_is_gone(self):                                # E37
        for name in ("PART_REF", "PART_TOKEN", "PART_JOIN", "PART_SEP", "PART_PAREN", "PART_SHORT_WORDS",
                     "_part_labels_in", "_is_part_label"):
            self.assertFalse(hasattr(c, name), name)

    def test_etc_and_e_g_end_a_sentence_for_e10(self):                     # E38, F13
        for mid in ("etc. See", "e.g. Then see", "vs. See", "i.e. See"):
            e = ex("From {date:rules-r7}, report within {period:rules-r7|seventy-two hours} " + mid
                   + " {ref:rules-r7}.", [claim("rules-r7")])
            self.bad(e, "same sentence")
        self.ok(ex("From {date:rules-r7}, report within {period:rules-r7|seventy-two hours} {ref:rules-r7}.",
                   [claim("rules-r7")]))

    def test_capital_rule_still_reads_e_g_as_inside_a_sentence(self):      # E38
        self.bad(self.c7("Report e.g. {period:rules-r7|Seventy-two hours} later."), "house form")

    def test_empty_inputs_fail(self):                                       # E40
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for name, body in (("empty.jsonl", ""), ("blank.jsonl", "\n\n  \n")):
                path = os.path.join(d, name)
                with open(path, "w") as f:
                    f.write(body)
                with self.assertRaises(c.EmptyInput):
                    c.read_rows(path)
            ok = os.path.join(d, "one.jsonl")
            with open(ok, "w") as f:
                f.write('{"id": "x"}\n')
            self.assertEqual(c.read_rows(ok), [{"id": "x"}])

    def test_icloud_placeholder_fails(self):                                # E40
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "b.jsonl")
            with open(path, "w") as f:
                f.write('{"id": "x"}\n')
            fake = mock.Mock(st_flags=c.SF_DATALESS)
            with mock.patch.object(c.os, "stat", return_value=fake):
                with self.assertRaises(c.EmptyInput) as cm:
                    c.read_rows(path)
            self.assertIn("placeholder", str(cm.exception))

    def test_checker_cli_fails_on_empty_batch_and_empty_law(self):          # E40
        import tempfile
        script = os.path.join(os.path.dirname(os.path.abspath(c.__file__)), "check_examples.py")
        with tempfile.TemporaryDirectory() as d:
            batch = os.path.join(d, "batch.jsonl")
            open(batch, "w").close()
            law = os.path.join(d, "law")
            os.mkdir(law)
            for name in ("dpdp-act-2023.jsonl", "dpdp-rules-2025.jsonl"):
                with open(os.path.join(law, name), "w") as f:
                    f.write('{"id": "act-s1", "number": "1"}\n')
            r = subprocess.run([sys.executable, script, "--law", law, batch], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("holds no rows", r.stdout)
            open(os.path.join(law, "dpdp-rules-2025.jsonl"), "w").close()
            with open(batch, "w") as f:
                f.write('{"id": "x"}\n')
            r = subprocess.run([sys.executable, script, "--law", law, batch], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("dpdp-rules-2025.jsonl holds no rows", r.stdout)


# The law-import folder is gitignored, so these tests run only where it exists. Point
# SETU_LAW_DIR at it from another checkout or a worktree; CI skips them.
REAL_LAW_DIR = os.environ.get("SETU_LAW_DIR") or os.path.join(
    os.path.dirname(__file__), "..", "..", "staging", "law-import")


@unittest.skipUnless(os.path.isdir(REAL_LAW_DIR), "needs the law-import folder")
class TestRealLaw(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.law = c.load_law(REAL_LAW_DIR)

    def date(self, ident, part=None):
        return c._date_for(self.law[ident], part)[0]

    def test_start_dates_by_part(self):
        self.assertEqual(self.date("act-s6", "9"), "2026-11-13")
        self.assertEqual(self.date("act-s6", "1"), "2027-05-13")
        self.assertEqual(self.date("act-s6", "10"), "2027-05-13")
        self.assertIsNone(self.date("act-s6"))
        self.assertEqual(self.date("act-s27", "1(d)"), "2026-11-13")
        self.assertEqual(self.date("act-s27", "2"), "2027-05-13")
        self.assertIsNone(self.date("act-s27", "1"))
        self.assertEqual(self.date("act-s44", "2"), "2027-05-13")
        self.assertEqual(self.date("act-s44", "3"), "2025-11-13")
        self.assertEqual(self.date("act-s8"), "2027-05-13")
        self.assertEqual(self.date("act-schedule"), "2027-05-13")

    def test_schedule_part_through_a_ref_slot_is_not_prose(self):          # E36
        pieces = c.parse_template("Children's data may be processed so {ref:rules-sch4-b}.")[0]
        rendered = c.render(pieces, self.law)
        self.assertIn("Part B", rendered)
        self.assertEqual(c.check_unit_words(c.prose_of(pieces)), [])
        self.assertTrue(c.check_unit_words("Children's data may be processed so (Fourth Schedule, Part B)."))

    def test_parts_follow_the_structure(self):
        def has(ident, part):
            kind = "rule" if ident.startswith("rules-r") else "section"
            rec = self.law[ident]
            return c._part_text(rec, f"{kind} {rec['number']}" + "".join(f"({x})" for x in c._part_labels(part))) is not None
        for part in ("2(b)(i)", "2(b)(vi)", "2(b)", "1(e)", "2"):
            self.assertTrue(has("rules-r7", part), part)
        for part in ("2(i)", "2(vi)", "1(i)", "2(f)", "3"):
            self.assertFalse(has("rules-r7", part), part)
        for part in ("j(i)", "j(ii)", "f", "i", "k"):
            self.assertTrue(has("act-s2", part), part)
        self.assertFalse(has("act-s2", "zz"))
        self.assertIn("Data Fiduciary", c._part_text(self.law["act-s2"], "section 2(i)"))

    def test_part_citation_prints_each_label_in_brackets(self):             # round 3 nit
        q = "within seventy-two hours of becoming aware of the breach, or within such longer period as the Board may allow"
        slots = [s for s in c.parse_template("See {ref:rules-r7#2(a)}.")[0] if isinstance(s, dict)]
        errs = c._claim_part_holds_quote(slots, self.law, "rules-r7", q)
        self.assertTrue(any("Rule 7(2)(a)" in x for x in errs), errs)
        self.assertFalse(any("(2(a))" in x for x in errs), errs)

    def test_real_batches_carry_only_checked_fields(self):                  # E20
        folder = os.path.join(os.path.dirname(__file__), "..", "..", "staging", "training-examples")
        for name in ("batch01.jsonl", "batch02.jsonl"):
            path = os.path.join(folder, name)
            if not os.path.exists(path):
                self.skipTest(f"{name} is not here (gitignored batch)")
            with open(path) as f:
                for line in f:
                    if line.strip():
                        row = __import__("json").loads(line)
                        self.assertEqual(c.check_fields(row), [], (name, row.get("id")))

    def test_claim_parts_against_the_real_rule_seven(self):                 # E30, F9
        q = "within seventy-two hours of becoming aware of the breach, or within such longer period as the Board may allow"

        def check(tt):
            cl = {"cite": "rules-r7", "quote": q, "text_template": tt,
                  "text": c.render(c.parse_template(tt)[0], self.law)}
            e = {"id": "X", "question": "q", "kind": "when", "reader": "business", "lane": "law_answers",
                 "answer_template": "From {date:rules-r7}, report {ref:rules-r7}.",
                 "answer": "From 13 May 2027, report (Rule 7).", "claims": [cl]}
            return c.check(e, self.law, as_of=AS_OF)
        for part in ("1", "1(a)", "2(a)", "2(b)(i)"):
            self.assertTrue(any("quote" in x for x in check("See {ref:rules-r7#" + part + "}.")), part)
        for part in ("2", "2(b)"):
            self.assertEqual(check("See {ref:rules-r7#" + part + "}."), [], part)

    def test_rules_notification_is_known(self):
        self.assertIn("gsr-846e-2025", c.KNOWN_NOTIFICATIONS)
        self.assertIn("gsr-843e-2025", c.KNOWN_NOTIFICATIONS)

    def test_real_example(self):
        e = {"id": "Q-00022", "question": "q", "kind": "when", "reader": "business", "lane": "law_answers",
             "answer_template": "From {date:rules-r7}: send the full report within {period:rules-r7|72 hours} "
                                "of finding out {ref:rules-r7}.",
             "answer": "From 13 May 2027: send the full report within 72 hours of finding out (Rule 7).",
             "claims": [{"text": "x", "text_template": "x", "cite": "rules-r7",
                         "quote": "within seventy-two hours of becoming aware of the breach, or within such longer period as the Board may allow"}]}
        self.assertEqual(c.check(e, self.law, as_of=AS_OF), [])


if __name__ == "__main__":
    unittest.main()
