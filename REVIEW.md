# Review rules: DPDPD-Knowledge-Infra

sd-code-review reads this file before its own checklist. Add a rule here only after Dilip approves it.

## Rules learned
- [2026-12-07] Tests never hardcode a home-directory path: find local-only data through an environment variable with a repo-relative default, and say in the PR when a test skips in CI (PR #17 F16, PR #18 F1).
- [2026-12-07] A check that must fail closed on free text uses an allow-list of what may remain, never a block-list of bad words; once a text heuristic has survived two fixes, switch it to an allow-list of the exact phrases the data uses (PR #17 rounds 1 to 3, PR #19 F10).
