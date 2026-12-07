# Plan: merge gate on main

**Status:** approved by Dilip 2026-12-05 and built in PR #22; T1, T5 and T6 still open
**Spec:** ./spec.md
**Date:** 2026-12-05

Order: T2, T3 and T4 on the branch; review; Dilip merges it; T1 (Dilip creates the
ruleset); T5 (live evals on a throwaway PR). The ruleset goes on after the workflow is
on main, so the gate can pass from day one.

### T1: Ruleset file and the command Dilip runs
- status: todo
- implements: AC1
- depends_on: T2
- files: specs/merge-gate/ruleset.json, specs/merge-gate/README.md
- risk: tier1
- notes: the gh guard blocks agents from API writes, so Dilip creates the ruleset in his
         own terminal (or Settings > Rules) and turns it off there in an emergency
- verify: gh api repos/SahuDilip1356/DPDPD-Knowledge-Infra/rulesets --jq '.[]|{name,enforcement}'

### T2: The /ship workflow
- status: done
- implements: AC3, AC4, AC5, AC8, AC9
- depends_on: none
- files: .github/workflows/sd-review-gate.yml, scripts/sd_review_gate/judge.py,
         scripts/sd_review_gate/test_judge.py
- risk: tier1
- notes: judge.py takes the event payload and the PR head and returns set or refuse with
         a reason; the workflow only wires it to the API, so the logic is unit-tested
- verify: python3 -m unittest scripts/sd_review_gate/test_judge.py

### T3: Agent hook against /ship comments (courtesy)
- status: done
- implements: AC10
- depends_on: none
- files: ~/.claude/hooks/sd/ship_comment_guard.py, ~/.claude/hooks/sd/tests/test_ship_comment_guard.py,
         ~/.claude/settings.json
- risk: tier1
- notes: adds a block, removes none; registered next to merge_gate.py and on every MCP tool;
         cut to a courtesy check after review round 3, since AC12 is the lock
- verify: python3 ~/.claude/hooks/sd/tests/test_ship_comment_guard.py

### T4: sd-ship merge step
- status: done
- implements: AC3
- depends_on: T2
- files: ~/.claude/skills/sd-ship/SKILL.md
- risk: tier2
- notes: after Ship and Dilip's accept, give him the exact `/ship <sha>` line for the PR,
         then merge with --match-head-commit once sd-review is green
- verify: grep -n "/ship" ~/.claude/skills/sd-ship/SKILL.md

### T5: Live evals on a throwaway PR
- status: todo
- implements: AC2, AC5, AC6, AC7, AC11, AC12
- depends_on: T1, T6
- files: specs/merge-gate/evidence.md
- risk: tier1
- notes: Dilip runs AC2's button check and AC7 in his own terminal, and posts `/ship <H>`
         once from the GitHub website and once from the mobile app: both must set the status
         (AC5, the app-posted check must not drop them). An agent's `/ship` must set nothing
         (AC12). The PR is closed unmerged afterwards
- verify: gh pr view <throwaway> --json mergeStateStatus

### T6: Agent account and its token
- status: todo
- implements: AC12
- depends_on: none
- files: ~/.claude/hooks/sd/gh_guard.py, ~/.claude/hooks/sd/tests/test_gh_guard_identity.py,
         specs/merge-gate/README.md
- risk: tier1
- notes: the gh_guard switch is built; Dilip creates the account, invites it, makes the
         classic `public_repo` token and stores it in the Keychain (README steps). Then, as
         an agent: `gh api user --jq .login` prints the agent account from Claude Code, from
         the terminal panel and from Cursor (a surface that prints Dilip is written down as a
         gap in AC12); `gh pr create` and `gh pr comment` with a harmless body work on the
         throwaway PR, so `public_repo` is enough
- verify: python3 ~/.claude/hooks/sd/tests/test_gh_guard_identity.py
