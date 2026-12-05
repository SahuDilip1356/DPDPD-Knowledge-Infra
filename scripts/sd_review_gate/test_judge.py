"""Tests for judge.py: which /ship comments may mark a PR head (specs/merge-gate AC3-AC5, AC8).
Run: python3 -m unittest scripts/sd_review_gate/test_judge.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import judge  # noqa: E402

HEAD = "587c1988700734375a49c956dfac097050353911"
OLD = "b4292e1d6dce21a29858f7dd27e2111012e8f116"
# Same 7-character prefix as HEAD, different commit: the forged-prefix race (security F1).
TWIN = "587c198" + "f" * 33
OWNER = "SahuDilip1356"


def event(body, login=OWNER, assoc="OWNER", action="created", pr=True):
    issue = {"number": 21}
    if pr:
        issue["pull_request"] = {"url": "https://api.github.com/repos/x/y/pulls/21"}
    return {"action": action, "issue": issue,
            "comment": {"body": body, "user": {"login": login}, "author_association": assoc}}


class TestJudge(unittest.TestCase):
    def verdict(self, ev, head=HEAD):
        return judge.judge(ev, head, OWNER)

    # AC3: Dilip's /ship with the full head
    def test_full_sha_sets(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD))[0], "set")

    def test_upper_case_hex_and_trailing_space_set(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD.upper() + "  \n"))[0], "set")

    def test_text_after_first_line_allowed(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD + "\nReviewed: Ship, accepted."))[0], "set")

    def test_crlf_from_the_website_sets(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD + "\r\nthanks"))[0], "set")

    def test_capital_command_sets(self):
        self.assertEqual(self.verdict(event("/Ship " + HEAD))[0], "set")

    # AC5: an app posting as Dilip (security A1)
    def test_posted_through_an_app_ignored(self):
        ev = event("/ship " + HEAD)
        ev["comment"]["performed_via_github_app"] = {"slug": "claude"}
        self.assertEqual(self.verdict(ev)[0], "ignore")

    def test_no_app_field_still_sets(self):
        ev = event("/ship " + HEAD)
        ev["comment"]["performed_via_github_app"] = None
        self.assertEqual(self.verdict(ev)[0], "set")

    # AC4: short, wrong or stale sha
    def test_short_sha_refused(self):
        action, reason = self.verdict(event("/ship 587c198"))
        self.assertEqual(action, "refuse")
        self.assertIn(HEAD, reason)

    def test_forged_prefix_twin_refused(self):
        # Dilip wrote the full reviewed head; a twin with the same prefix was pushed before the run.
        self.assertEqual(self.verdict(event("/ship " + HEAD), head=TWIN)[0], "refuse")

    def test_old_head_refused(self):
        action, reason = self.verdict(event("/ship " + OLD))
        self.assertEqual(action, "refuse")
        self.assertIn(HEAD, reason)

    def test_no_sha_refused(self):
        self.assertEqual(self.verdict(event("/ship"))[0], "refuse")

    def test_non_hex_refused(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD[:-1] + "z"))[0], "refuse")

    def test_two_shas_refused(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD + " " + OLD))[0], "refuse")

    def test_sha_longer_than_head_refused(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD + "0"))[0], "refuse")

    def test_bad_head_refused(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD), head="")[0], "refuse")
        self.assertEqual(self.verdict(event("/ship " + HEAD), head="not-a-sha")[0], "refuse")

    # AC5: only the owner, and nobody else gets a reply
    def test_other_user_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, login="someone", assoc="NONE"))[0], "ignore")

    def test_collaborator_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, login="someone", assoc="COLLABORATOR"))[0],
                         "ignore")

    def test_owner_login_without_owner_association_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, assoc="CONTRIBUTOR"))[0], "ignore")

    def test_owner_association_other_login_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, login="someone"))[0], "ignore")

    def test_owner_login_case_insensitive(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, login="sahudilip1356"))[0], "set")

    def test_no_owner_configured_ignored(self):
        self.assertEqual(judge.judge(event("/ship " + HEAD), HEAD, "")[0], "ignore")

    # Not a command: ignored without a reply
    def test_edited_comment_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, action="edited"))[0], "ignore")

    def test_issue_not_pr_ignored(self):
        self.assertEqual(self.verdict(event("/ship " + HEAD, pr=False))[0], "ignore")

    def test_ship_not_first_ignored(self):
        self.assertEqual(self.verdict(event("Will /ship " + HEAD + " later"))[0], "ignore")
        self.assertEqual(self.verdict(event("ok\n/ship " + HEAD))[0], "ignore")

    def test_other_word_ignored(self):
        self.assertEqual(self.verdict(event("/shipit " + HEAD))[0], "ignore")
        self.assertEqual(self.verdict(event("/ship-it " + HEAD))[0], "ignore")

    def test_leading_space_ignored(self):
        self.assertEqual(self.verdict(event(" /ship " + HEAD))[0], "ignore")

    def test_missing_fields_ignored(self):
        self.assertEqual(judge.judge({}, HEAD, OWNER)[0], "ignore")
        self.assertEqual(judge.judge({"action": "created", "issue": {"pull_request": {}}}, HEAD, OWNER)[0],
                         "ignore")


class TestCli(unittest.TestCase):
    """The workflow calls judge.py as a script and reads one JSON line."""

    def run_cli(self, ev, head=HEAD, owner=OWNER):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(ev, f)
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, "judge.py"), "--event", f.name,
                                "--head", head, "--owner", owner], capture_output=True, text=True, timeout=10)
        finally:
            os.unlink(f.name)
        return r.returncode, json.loads(r.stdout)

    def test_cli_set(self):
        code, out = self.run_cli(event("/ship " + HEAD))
        self.assertEqual((code, out["action"], out["sha"]), (0, "set", HEAD))

    def test_cli_refuse(self):
        code, out = self.run_cli(event("/ship 587c198"))
        self.assertEqual((code, out["action"]), (0, "refuse"))
        self.assertEqual(out["sha"], HEAD)

    def test_cli_bad_event_file_refuses(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "judge.py"), "--event", "/nonexistent.json",
                            "--head", HEAD, "--owner", OWNER], capture_output=True, text=True, timeout=10)
        self.assertEqual(json.loads(r.stdout)["action"], "refuse")


if __name__ == "__main__":
    unittest.main()
