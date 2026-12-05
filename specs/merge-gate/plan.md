# Plan: merge gate on main

**Status:** draft, evals pending Dilip's approval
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
- status: todo
- implements: AC3, AC4, AC5, AC8, AC9
- depends_on: none
- files: .github/workflows/sd-review-gate.yml, scripts/sd_review_gate/judge.py,
         scripts/sd_review_gate/test_judge.py, scripts/sd_review_gate/fixtures/
- risk: tier1
- notes: judge.py takes the event payload and the PR head and returns set or refuse with
         a reason; the workflow only wires it to the API, so the logic is unit-tested
- verify: python3 -m unittest scripts/sd_review_gate/test_judge.py

### T3: Agent hook against /ship comments
- status: todo
- implements: AC10
- depends_on: none
- files: ~/.claude/hooks/sd/ship_comment_guard.py, ~/.claude/hooks/sd/test_ship_comment_guard.py,
         ~/.claude/settings.json
- risk: tier1
- notes: adds a block, removes none; registered next to merge_gate.py
- verify: python3 -m unittest ~/.claude/hooks/sd/test_ship_comment_guard.py

### T4: sd-ship merge step
- status: todo
- implements: AC3
- depends_on: T2
- files: ~/.claude/skills/sd-ship/SKILL.md
- risk: tier2
- notes: after Ship and Dilip's accept, give him the exact `/ship <sha>` line for the PR,
         then merge with --match-head-commit once sd-review is green
- verify: grep -n "/ship" ~/.claude/skills/sd-ship/SKILL.md

### T5: Live evals on a throwaway PR
- status: todo
- implements: AC2, AC6, AC7, AC11
- depends_on: T1
- files: specs/merge-gate/evidence.md
- risk: tier1
- notes: Dilip runs AC2's button check and AC7 in his own terminal; the PR is closed
         unmerged afterwards
- verify: gh pr view <throwaway> --json mergeStateStatus
