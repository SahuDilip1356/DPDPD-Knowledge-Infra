"""Decide whether a PR comment may mark the PR's head as reviewed (specs/merge-gate).

A comment marks the head only when all of these hold:
- it is a new comment (action "created") on a pull request, not an issue;
- its first line is exactly `/ship <sha>`, with 7 to 40 hex characters;
- its author is the repo owner, by login and by author_association OWNER;
- the sha is the start of the PR's current head.

judge() returns (action, reason): "set" marks the head, "refuse" replies with the reason,
"ignore" does nothing (the comment is not a /ship command). As a script it prints one JSON line
{"action", "reason", "sha"} for the workflow; any error refuses.
"""
import argparse
import json
import re
import sys

COMMAND = re.compile(r"/ship(?=\s|$)")
LINE = re.compile(r"/ship[ \t]+([0-9a-fA-F]{7,40})[ \t]*")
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
        return "refuse", f"/ship counts only from the repo owner ({owner or 'unknown'}); this comment is from {login or 'unknown'}"
    head = (head or "").lower()
    if not FULL_SHA.fullmatch(head):
        return "refuse", "could not read the PR's head commit"
    m = LINE.fullmatch(first)
    if not m:
        return "refuse", f"write the first line as `/ship <sha>` with 7 to 40 characters of the head, e.g. `/ship {head[:7]}`"
    sha = m.group(1).lower()
    if not head.startswith(sha):
        return "refuse", f"{sha} is not the PR's current head; the head is {head[:7]} (`/ship {head[:7]}`)"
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
