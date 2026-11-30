"""Tests for the v2-to-template converter (E14).

Run: python3 -m unittest scripts/training_examples/test_convert_to_template.py -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import convert_to_template as conv  # noqa: E402

LAW = {
    "rules-r4": {"id": "rules-r4", "citation": "Rule 4", "number": "4",
                 "text": "4. (1) A person who fulfils the conditions for registration of Consent Managers may apply",
                 "in_force": [{"provision": "rule 4", "from": "2026-11-13"}]},
    "rules-r7": {"id": "rules-r7", "citation": "Rule 7", "number": "7",
                 "text": "7. (2) (b) within seventy-two hours of becoming aware of the breach, or within such longer period",
                 "in_force": [{"provision": "rule 7", "from": "2027-05-13"}]},
}
Q4 = "A person who fulfils the conditions for registration of Consent Managers may apply"
Q7 = "within seventy-two hours of becoming aware of the breach"


def ex(answer):
    return {"id": "X", "answer": answer, "claims": [{"text": "x", "cite": "rules-r4", "quote": Q4},
                                                    {"text": "x", "cite": "rules-r7", "quote": Q7}]}


class TestAttribution(unittest.TestCase):
    def setUp(self):
        conv.LAW.clear()
        conv.LAW.update(LAW)
        conv.FLAGS.clear()

    def test_sentence_naming_a_provision_with_another_date_is_flagged(self):
        conv.convert(ex("Rule 4 and Rule 7 start on 13 November 2026. Report within 72 hours (Rule 7)."))
        self.assertTrue(any("Rule 7" in f or "rules-r7" in f for f in conv.FLAGS), conv.FLAGS)

    def test_clean_sentence_is_not_flagged(self):
        tpl = conv.convert(ex("From 13 May 2027, report within 72 hours (Rule 7). Consent Managers register (Rule 4)."))
        self.assertIn("{date:rules-r7}", tpl)
        self.assertIn("{period:rules-r7|72 hours}", tpl)

    def test_figure_quoted_by_another_provision_is_flagged(self):
        conv.convert(ex("From 13 May 2027, apply within 72 hours (Rule 4)."))
        self.assertTrue(any("72 hours" in f for f in conv.FLAGS), conv.FLAGS)


class TestClaims(unittest.TestCase):
    def setUp(self):
        conv.LAW.clear()
        conv.LAW.update(LAW)
        conv.FLAGS.clear()

    def test_claim_text_becomes_a_template_with_its_own_provision(self):   # E35
        cl = {"text": "Full report within 72 hours (Rule 7).", "cite": "rules-r7", "quote": Q7}
        self.assertEqual(conv.claim_template(cl), "Full report within {period:rules-r7|72 hours} {ref:rules-r7}.")

    def test_invalid_date_is_unresolved_not_a_crash(self):                # E32
        with self.assertRaises(conv.Unresolved):
            conv.claim_template({"text": "From 31 February 2027.", "cite": "rules-r7", "quote": Q7})


class TestRewriteChains(unittest.TestCase):
    def test_a_chain_of_claim_rewrites_reruns_from_the_original(self):
        rw = {"X#claim1": [["Under 18.", "Under eighteen."], ["Under eighteen.", "Under eighteen years."]]}
        e = {"id": "X", "answer": "a", "claims": [{"text": "Under 18.", "cite": "act-s2", "quote": "q"}]}
        conv.apply_rewrites(e, rw)
        self.assertEqual(e["claims"][0]["text"], "Under eighteen years.")
        saved = [{"cite": "act-s2", "quote": "q", "text": "Under 18."}]
        train, v2 = conv.split_v2([dict(e, answer_v2="a", claims_v2=saved)])
        self.assertNotIn("claims_v2", train[0])
        rerun = dict(train[0], claims=[dict(cl) for cl in train[0]["claims"]])
        self.assertEqual(conv.restore_originals(rerun, v2[0]), [])
        conv.apply_rewrites(rerun, rw)
        self.assertEqual(rerun["claims"][0]["text"], "Under eighteen years.")


class TestRestoreByKey(unittest.TestCase):                                 # F12
    def _row(self):
        return {"id": "Q-00004", "claims": [
            {"cite": "act-s3", "quote": "offering goods or services to Data Principals", "text": "Businesses outside India."},
            {"cite": "act-s3", "quote": "personal data processed by an individual", "text": "Personal use is exempt."}]}

    def test_originals_follow_their_claim_not_its_position(self):
        e = self._row()
        saved = {"claims_v2": conv.claims_v2_of(e)}
        e["claims"] = list(reversed(e["claims"]))
        for cl in e["claims"]:
            cl["text"] = "rewritten"
        self.assertEqual(conv.restore_originals(e, saved), [])
        self.assertEqual([cl["text"] for cl in e["claims"]], ["Personal use is exempt.", "Businesses outside India."])

    def test_a_deleted_claim_is_unresolved_and_moves_no_text(self):
        """The round 2 repro: delete the first claim of Q-00004 and rerun."""
        e = self._row()
        saved = {"claims_v2": conv.claims_v2_of(e)}
        del e["claims"][0]
        probs = conv.restore_originals(e, saved)
        self.assertTrue(probs)
        self.assertEqual(e["claims"][0]["text"], "Personal use is exempt.")

    def test_a_changed_quote_or_an_added_claim_is_unresolved(self):
        e = self._row()
        saved = {"claims_v2": conv.claims_v2_of(e)}
        e["claims"][1]["quote"] = "personal data processed by an individual for"
        self.assertTrue(conv.restore_originals(e, saved))
        e = self._row()
        saved = {"claims_v2": conv.claims_v2_of(e)}
        e["claims"].append({"cite": "act-s4", "quote": "q", "text": "New."})
        self.assertTrue(conv.restore_originals(e, saved))

    def test_unkeyed_originals_are_unresolved(self):
        e = self._row()
        self.assertTrue(conv.restore_originals(e, {"claims_v2": ["Businesses outside India.", "x"]}))


class TestOutputs(unittest.TestCase):
    def test_rewrites_reach_the_answer_and_named_claims(self):
        e = {"id": "X", "answer": "a rule here", "claims": [{"text": "Rule 4, one year.", "cite": "rules-r1", "quote": "q"}]}
        conv.apply_rewrites(e, {"X": [["a rule", "a requirement"]], "X#claim1": [["Rule 4", "Consent Manager rules"]]})
        self.assertEqual(e["answer"], "a requirement here")
        self.assertEqual(e["claims"][0]["text"], "Consent Manager rules, one year.")
        conv.apply_rewrites(e, {"X#claim1": [["Rule 4", "Consent Manager rules"]]})   # rerun: no-op
        self.assertEqual(e["claims"][0]["text"], "Consent Manager rules, one year.")
        with self.assertRaises(SystemExit):
            conv.apply_rewrites(e, {"X#claim1": [["not there", "x"]]})

    def test_rows_drop_answer_v2_and_v2_goes_to_its_own_file(self):        # E20
        row = {"id": "X", "answer": "a", "answer_v2": "old", "answer_template": "a"}
        train, v2 = conv.split_v2([row])
        self.assertNotIn("answer_v2", train[0])
        self.assertEqual(v2, [{"id": "X", "answer_v2": "old", "claims_v2": []}])

    def _run_main(self, src_rows, v2_rows=None, check_errs=None, unresolved=False):
        """Run the converter on a temp batch; return (exit code, write_files calls).
        check_errs stubs the checker's answer for every row (None runs the real checker);
        unresolved makes the answer conversion raise Unresolved."""
        import json
        import tempfile
        from unittest import mock
        calls = []
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "b.jsonl")
            with open(src, "w") as f:
                f.write("".join(json.dumps(r) + "\n" for r in src_rows))
            if v2_rows is not None:
                with open(os.path.join(d, "b_v2_answers.jsonl"), "w") as f:
                    f.write("".join(json.dumps(r) + "\n" for r in v2_rows))
            argv = ["convert_to_template.py", "--law", d, "--name", "b", src]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(conv.c, "load_law", return_value=LAW), \
                    mock.patch.object(conv.safe_output, "write_files", side_effect=lambda *a, **k: calls.append(a)):
                stubs = []
                if check_errs is not None:
                    stubs.append(mock.patch.object(conv.c, "check", return_value=check_errs))
                if unresolved:
                    stubs.append(mock.patch.object(conv, "convert", side_effect=conv.Unresolved("no slot fits")))
                for st in stubs:
                    st.start()
                try:
                    with self.assertRaises(SystemExit) as cm:
                        conv.main()
                finally:
                    for st in stubs:
                        st.stop()
        return cm.exception.code, calls

    def test_unresolved_restore_writes_nothing(self):                       # E39
        """The review's repro: a claim's quote shortened after its original was saved."""
        row = {"id": "X", "answer": "Apply under the Rules.",
               "claims": [{"text": "Apply.", "cite": "rules-r4", "quote": Q4}]}
        saved = {"id": "X", "answer_v2": "Apply under the Rules.", "claims_v2": conv.claims_v2_of(row)}
        row["claims"][0]["quote"] = Q4[:-6]
        for _ in range(2):                    # the second run must report the same problem
            code, calls = self._run_main([row], [saved], check_errs=[])   # only the restore can block
            self.assertEqual(code, 1)
            self.assertEqual(calls, [])

    def _row(self):
        return {"id": "X", "answer": "Apply under the Rules.",
                "claims": [{"text": "Apply.", "cite": "rules-r4", "quote": Q4}]}

    def test_a_clean_run_still_writes(self):                                # E39, E50, the other side
        code, calls = self._run_main([self._row()], check_errs=[])
        self.assertEqual((code, len(calls)), (0, 1))

    def test_a_failing_row_writes_nothing(self):                            # E50, A2
        code, calls = self._run_main([self._row()], check_errs=["prose has 'part'"])
        self.assertEqual((code, calls), (1, []))

    def test_an_unresolved_template_writes_nothing(self):                   # E50, A2
        code, calls = self._run_main([self._row()], check_errs=[], unresolved=True)
        self.assertEqual((code, calls), (1, []))

    def test_a_template_without_its_v2_original_writes_nothing(self):       # E50, P1
        """The review's repro: the v2 file moved aside, so a row that already has a template
        would take its rendered text as the reviewed original."""
        row = dict(self._row(), answer_template="Apply under the Rules.")
        code, calls = self._run_main([row], check_errs=[])
        self.assertEqual((code, calls), (1, []))
        saved = {"id": "X", "answer_v2": "Apply under the Rules.", "claims_v2": conv.claims_v2_of(row)}
        code, calls = self._run_main([row], [saved], check_errs=[])
        self.assertEqual((code, len(calls)), (0, 1))

    def test_empty_batch_fails_and_writes_nothing(self):                     # E40
        code, calls = self._run_main([])
        self.assertEqual(code, 1)
        self.assertEqual(calls, [])

    def test_outputs_go_through_the_safe_writer(self):
        import inspect
        src = inspect.getsource(conv.main)
        self.assertIn("safe_output.write_files", src)
        self.assertNotIn('open(a.out', src)
        self.assertNotIn('open(a.report', src)


if __name__ == "__main__":
    unittest.main()
