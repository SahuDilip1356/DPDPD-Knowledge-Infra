"""Decide whether a PR comment may mark the PR's head as reviewed (specs/merge-gate).

A comment marks the head only when all of these hold:
- it is a new comment (action "created") on a pull request, not an issue;
- its author is the repo owner, by login and by author_association OWNER;
- its first line is exactly `/ship <sha>` with the full 40-character sha;
- the sha is the PR's current head.

A short sha is refused: an attacker can make a commit with the same 7-character prefix and
push it between the comment and the run (security review of e66f259, F1).

judge() returns (action, reason): "set" marks the head, "refuse" replies with the reason,
"ignore" does nothing (not a /ship command, or not from the owner: no reply, so nobody can make
the bot spam a PR). As a script it prints one JSON line
{"action", "reason", "sha"} for the workflow; any error refuses.
"""
import argparse
import json
import re
import sys

COMMAND = re.compile(r"/ship(?=\s|$)", re.IGNORECASE)
LINE = re.compile(r"/ship[ \t]+([0-9a-fA-F]{40})[ \t]*", re.IGNORECASE)
FULL_SHA = re.compile(r"[0-9a-f]{40}")


def judge(event, head, owner):
    if not isinstance(event, dict) or event.get("action") != "created":
        return "ignore", "not a new comment"
    issue = event.get("issue") or {}
    if not issue.get("pull_request"):
        return "ignore", "not a pull request"
    comment = event.get("comment") or {}
    first = (comment.get("body") or "").replace("\r", "").split("\n", 1)[0]
    if not COMMAND.match(first):
        return "ignore", "not a /ship command"

    login = ((comment.get("user") or {}).get("login") or "")
    if not owner or login.lower() != owner.lower() or comment.get("author_association") != "OWNER":
        return "ignore", f"/ship counts only from the repo owner ({owner or 'unknown'}); this comment is from {login or 'unknown'}"
    if comment.get("performed_via_github_app"):
        # Posted through a GitHub App (an integration acting for Dilip), not typed by him. A personal or
        # gh token leaves this field empty; agents are kept out by running as the agent account (AC12).
        return "ignore", "/ship posted through an app does not count"
    head = (head or "").lower()
    if not FULL_SHA.fullmatch(head):
        return "refuse", "could not read the PR's head commit"
    m = LINE.fullmatch(first)
    if not m:
        return "refuse", f"write the first line as `/ship` and the full 40-character head: `/ship {head}`"
    sha = m.group(1).lower()
    if sha != head:
        return "refuse", f"{sha[:12]} is not the PR's current head; the head is {head} (`/ship {head}`)"
    return "set", f"/ship {head[:7]} by {login}"


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--event", required=True)
    p.add_argument("--head", required=True)
    p.add_argument("--owner", required=True)
    a = p.parse_args(argv)
    try:
        with open(a.event, encoding="utf-8") as f:
            event = json.load(f)
        action, reason = judge(event, a.head, a.owner)
    except Exception as e:  # any surprise refuses; the head stays unmarked
        action, reason = "refuse", f"the gate hit an error ({type(e).__name__})"
    print(json.dumps({"action": action, "reason": reason, "sha": (a.head or "").lower()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
