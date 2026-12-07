# Intent: no merge into main without a Ship review of the exact head

**Status:** approved by Dilip 2026-12-05 (PR #22)
**Owner:** Dilip Sahu
**Date:** 2026-12-05

## Problem

On 2026-11-30 at 16:32:25 UTC, PR #20 was squash-merged into main at `2bd6da1`. That
head had been reviewed 45 seconds earlier with the verdict Fix first, and it let part
labels into training data ("They take part in a b."). No agent ran the merge. It was a
click on Merge, on GitHub or on the PR button in the Claude app.

The merge guard (`~/.claude/hooks/sd/merge_gate.py`) only sees `gh pr merge` run through
Bash inside a Claude session. A click in any UI never reaches it. Even for Bash merges
it asks instead of blocking, and it checks the review's branch, not its head. main has
no branch protection and no ruleset.

## Goals

### G1: Every merge into main, from any interface, needs a mark on the exact PR head
A merge from GitHub's website, the Claude app's PR button, the gh CLI or an agent is
refused until the PR's current head commit carries a passing `sd-review` check. A new
push leaves the new head without it.

### G2: Only Dilip can give the mark
The mark comes from Dilip's own comment `/ship <sha>` on the PR, checked by a workflow
on main. A status posted with a personal token does not count. Agents act on GitHub as a
separate agent account, so a `/ship` from an agent is not Dilip's and the workflow ignores
it; a local hook also stops the attempt as a courtesy. The agent account covers `gh` run
through Dilip's gh guard by an agent that marks itself (Claude Code, Codex, an AI_AGENT
setting). The paths it does not cover are listed under AC12.

### G3: Today's flow stays short
Review, Ship verdict, Dilip's comment, merge. One line typed by Dilip on the PR, which
works from his phone. CI that runs today keeps running.

## Non-goals

### NG1: Not a defence against a hostile agent with Dilip's token or push rights
Such an agent could edit the ruleset, post as Dilip, or push a branch whose own workflow
sets `sd-review` (the check is pinned to GitHub Actions as a whole, not to one workflow).
This closes the accident that happened (a merge at a Fix-first head), not a deliberate
attack. A new workflow with `statuses: write` is a review finding; a dedicated GitHub App
would close the gap if it is ever needed.

### NG2: No change to the review itself
sd-code-review, sd-security and the `.sd/review.md` record stay as they are. The
records are not published on the public repo.

### NG3: No new required checks for the existing CI jobs
Making the wiki and backend jobs required is a separate decision.

## Assumptions

### A1: Rulesets work on this repo at no cost
The repo is public, so rulesets and required status checks are on the free plan.
- validate_by: T1: the ruleset shows as active in `gh api repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets` after Dilip creates it

### A2: A required check can be pinned to GitHub Actions
A required status check can name the GitHub Actions app (id 15368) as its only source,
so a status posted with Dilip's personal token does not satisfy it. Any Actions workflow
in the repo can still satisfy it (NG1).
- validate_by: T5: AC7, run by Dilip in his own terminal

### A3: issue_comment workflows run from main, not from the PR
A comment-triggered workflow uses the workflow file on the default branch, so a PR
cannot change the check that judges it.
- validate_by: T5: AC8, a PR that edits the workflow still gets the main version's verdict

### A5: The agent account can work through a classic token
GitHub's fine-grained tokens cannot reach a repository the account only collaborates on
(docs: "Managing your personal access tokens", limitations), so the agent account uses a
classic token with only `public_repo`. On Dilip's repos the collaborator role limits it to
this one; it can also write to the agent's own public repos and comment on any public repo
as the agent, which never counts as Dilip.
- validate_by: T6: `gh api user --jq .login` from an agent prints the agent account, and
  `gh pr view` on this repo works

### A4: Nothing pushes straight to main today
All changes reach main through PRs, so requiring a PR breaks no automation.
- validate_by: T1: `git log --first-parent origin/main` since 2026-10-01 shows only PR merges
