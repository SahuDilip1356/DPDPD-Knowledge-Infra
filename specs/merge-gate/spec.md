# Spec: merge gate on main

**Status:** AC1-AC11 approved 2026-12-05; AC3, AC4, AC5, AC7, AC10 amended after review rounds 1 to 5 and AC12 added, approved by Dilip 2026-12-05 (PR #22)
**Intent:** ./intent.md
**Date:** 2026-12-05

## Behavior

A ruleset on the default branch requires a pull request and a passing `sd-review`
status, set by GitHub Actions, on the PR's head commit. Nobody is on its bypass list.

When the review says Ship and Dilip accepts, Dilip comments `/ship <sha>` on the PR,
where `<sha>` is the full 40-character head; the agent gives him the line to paste. A short
sha is refused: a PR author can make a commit with the same 7-character prefix and push it
between the comment and the run. The workflow `sd-review-gate.yml` runs only on the owner's
`/ship` comments. It sets `sd-review` to success on the head only if the sha equals the
current head. Otherwise it sets nothing and replies with the reason. Other people's `/ship`
comments start no run and get no reply.

Agents never post `/ship`. A hook refuses any agent command that would.

## Acceptance criteria (the evals)

### AC1: The ruleset is active with no bypass
- traces: G1
- given: Dilip has created the ruleset from `ruleset.json`
- when: `gh api repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets/<id>` is read
- then: enforcement is `active`, the target includes `~DEFAULT_BRANCH`, `bypass_actors`
        is empty, and the rules hold `pull_request` and `required_status_checks` with
        context `sd-review` and integration_id 15368

### AC2: A PR without the mark cannot be merged
- traces: G1
- given: a throwaway docs-only PR whose CI has passed and with no `/ship` comment
- when: `gh pr view <n> --json mergeStateStatus` is read, and Dilip tries the Merge
        button on GitHub
- then: the state is `BLOCKED` and the button is disabled, naming the required
        `sd-review` check

### AC3: Dilip's /ship with the right sha marks the head
- traces: G1, G3
- given: the throwaway PR at head H
- when: Dilip comments `/ship <H, all 40 characters>`
- then: within 2 minutes H has status `sd-review` = success, created by
        `github-actions[bot]`, and `mergeStateStatus` is `CLEAN`

### AC4: A wrong or stale sha marks nothing
- traces: G1
- given: the throwaway PR at head H
- when: Dilip comments `/ship <first 7 of H>`, `/ship <full sha of an older commit>`, and
        `/ship <H>` after a commit T with H's 7-character prefix replaced H (unit test)
- then: no success status is set, and the workflow replies naming the expected head

### AC5: Someone else's /ship marks nothing and gets no reply
- traces: G2
- given: an `issue_comment` payload whose author_association is not OWNER, or Dilip's
  `/ship <H>` posted through a GitHub App (`performed_via_github_app` set)
- when: the workflow's `if:` and `judge.py` read it (unit test, and the `if:` by reading)
- then: for a non-owner the job does not start; in both cases `judge.py` returns ignore and
  nothing is posted. T5 checks that `/ship` typed on the website and in the mobile app still sets

### AC6: A push after /ship needs a new /ship
- traces: G1
- given: the throwaway PR after AC3
- when: a new commit is pushed
- then: the new head has no `sd-review` status and `mergeStateStatus` is `BLOCKED`

### AC7: A status posted with a personal token does not count
- traces: G2
- given: the throwaway PR at a head with no mark
- when: Dilip, in his own terminal, posts status `sd-review` = success on the head with
        `gh api repos/.../statuses/<sha>`
- then: `mergeStateStatus` stays `BLOCKED`. (The pin is to the GitHub Actions app, so a status
        from any other Actions workflow would count: NG1 covers that, and only
        `sd-review-gate.yml` holds `statuses: write`.)

### AC8: A PR cannot change its own judge
- traces: G2
- given: a PR that edits `sd-review-gate.yml` to always succeed
- when: Dilip comments `/ship abc1234` (a wrong sha) on it
- then: the version on main runs and no success status is set

### AC9: The workflow is small and holds no secrets
- traces: G2
- given: `sd-review-gate.yml`
- when: it is read
- then: it triggers on `issue_comment` only, never checks out PR code, uses only
        `GITHUB_TOKEN` with `contents: read`, `statuses: write`,
        `pull-requests: read` and `issues: write`, and any action it uses is pinned to a full commit sha

### AC10: The hook stops an agent's plain /ship attempt (courtesy)
- traces: G2
- given: the agent hook `ship_comment_guard.py` and its tests
- when: an agent's shell command runs `gh pr|issue comment`, `gh api` with comments or
        `addComment`, or curl to github.com with `/ship` and a sha or built value in the same
        call; or a comment, review or typing MCP tool sends such text
- then: the hook denies it and tells the agent to give Dilip the line. Commands that start
        with git, grep, cat and similar, `gh pr create`, `gh pr review`, reads, messages to
        Dilip, docs and widgets pass. It does not follow files, variables or scripts: AC12 is
        the lock. `test_ship_comment_guard.py` passes, including a 3-second cap on huge input

### AC11: Today's CI still runs
- traces: G3
- given: the throwaway PR
- when: its checks are listed
- then: release-gate, spec-chain and Vercel ran as before, and none became required

### AC12: Agents act on GitHub as the agent account
- traces: G2
- given: the agent account is a collaborator and its token is in the login Keychain as
         `sd-agent-github`
- when: an agent (CLAUDECODE, AI_AGENT or CODEX_* set) runs `gh`
- then: gh runs with the agent account's token, Dilip's own terminal is untouched, a missing
        Keychain item is reported on stderr, and the token is never printed
        (`test_gh_guard_identity.py`); an agent runs only plain `gh auth status` and
        `gh auth token` (any other auth form, flag or alias is stopped); on the throwaway PR a `/ship <H>` posted by
        an agent is ignored by the workflow and sets nothing
- known gaps, where an honest agent still acts as Dilip and only the courtesy hook (Claude
  Code only) stands in the way:
  - `git push` uses Dilip's saved git login; a push cannot post a comment
  - gh run by its full path, or from a shell where `~/.local/bin` is not first on PATH
  - an agent that sets no marker (Cursor until T6 checks it; the terminal panel until T6
    checks it)
  - Dilip's signed-in browser driven by an agent, and a GitHub MCP connector signed in as
    Dilip (none connected today)
  - no agent token in the Keychain: gh says so and runs as Dilip
