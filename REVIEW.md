# REVIEW.md

Rules for reviewing this repo. sd-code-review reads this file first; its own checklist covers
everything not listed here.

## Learned rules

Each rule came from a finding that repeated. Add a rule only after Dilip says yes.

- [2026-12-07, approved by Dilip] Tests never hardcode a home-directory path. Local-only data is found through an
  environment variable with a repo-relative default, and the PR says when a test skips in CI.
  (PR #17 F16, PR #18 F1)
- [2026-12-07, approved by Dilip] A check that must fail closed on free text uses an allow-list of what may remain,
  never a block-list of bad words. Once a text heuristic has needed two fixes, switch it to an
  allow-list of the exact phrases the data uses. (PR #17 rounds 1 to 3; PR #19 F10)
