# Plan review
date: 2026-12-22
branch: spec/wiki-platform
head: e3b56c5
plan: specs/dpdpa-wiki-platform/plan.md
modes: engineering, design
verdict: Revise
size: Hold (scope approved by Dilip, 2026-12-22)
counts: issues 27, accepted 0, rejected 0, unresolved 27, critical gaps 4, appendix 3

## Intent
dpdpa.wiki gains public /updates and /sources pages built from the official registry. The backend gains fused law-lane retrieval with start-date status and a versioned `/v1/ask`, and a frozen benchmark plus a bake-off choose the reader model. It has worked when recall rises on a metric that measures retrieval, the pages build from real entries, and another SaralPrivacy site calls `/v1/ask`.

## Method
- sd-plan-review in Engineering mode, plus Design mode for the two pages.
- Three zero-context EGM reviewers on plan.md: implementation-readiness, codebase-details and zoom-out.
- I verified every finding against the code. The validator passes: `python3 scripts/validate_chain.py specs/dpdpa-wiki-platform` gives PASS.

## What already exists
- BM25 keyword retrieval with a refusal floor → `keyword_ranker.py:18,78`, reused (it becomes the keyword lane and the refusal gate).
- Law loading, keyed by label → `corpus_contract.load_law()` (`corpus_contract.py:49`), reused by T2, T4 and T1.
- Start-date logic → `deployments/dpdpa-wiki/src/lib/dates.js:16` `isInForce()`. Port it rather than redesign it.
- Cost metering and the budget stop → `MeteredModelClient`, `PRICES`, `BudgetExceeded` in `evals/real_corpus.py:59-259`, reused by T9.
- GDPR-terms answer check with the asker-echo exception → `build_knowledge_objects.py:355-358`, reused by T5.
- 503 on outage and per-IP rate limit → `api_service.py:162-177, 274-284`. `/v1/ask` should wrap `post_query`.
- Registry loader and validator → `official_sources.load_registry` (`official_sources.py:137`). T6 must mirror its checks in JS.
- Sitemap and prerender list → `seo.js:274 publicRoutes()` and `prerender.mjs:69,113`, reused.
- Workspace changes feed → `ChangesFeed.jsx:19-36` (Supabase `regulatory_events` with mock fallback). The plan has to say whether /updates replaces it.

## Engineering

### Error and rescue map (new paths)
```
CODE PATH              | WHAT FAILS                         | HANDLED HOW (plan)          | USER SEES          | TEST? | LOGGED?
Pinecone host cache    | control plane 5xx/timeout          | retry next query (AC2)      | keyword-only answer| yes   | print
exact_match labels     | provisions.json absent in image    | NOT HANDLED                 | nothing/crash      | no    | no     <- critical gap
law-lane filter        | object has no lane field           | NOT HANDLED (fails open)    | non-law answer     | no    | no     <- critical gap
status_on_as_of        | in_force_from source absent in prod| NOT HANDLED                 | wrong/blank status | no    | no     <- critical gap
/v1/ask consumer       | spoofed consumer value             | NOT HANDLED (body field)    | n/a                | no    | no     <- critical gap
/v1/ask outage         | ModelUnavailable                   | 503 (body shape unspecified)| retry message      | AC9   | yes
/v1/ask bad as_of_date | malformed or future date           | unspecified                 | 422 by default     | no    | no
vite registry load     | YAML missing or invalid entry      | unspecified                 | build fails / empty| no    | no
bake-off --live        | no --max-cost-usd                  | refuse (NFR)                | message            | no    | -
```

### Test matrix gaps
- None of the verify steps runs the existing suites (backend `python -m pytest -q`, wiki `npx vitest run`), so regressions in `test_reasoning_pipeline.py`, `test_grounded_flag.py`, `test_hardening.py`, `test_factory.py` and `navigation.test.js` go unseen until CI. The regression rule makes this a required task.
- The `/v1/ask` abuse case is missing: an unknown or spoofed consumer, and a cross-consumer quota.

## Issues
Each issue is numbered, with the fix I recommend. All are Unresolved until Dilip answers.

### Blockers
- **P1 [T4] The 85% offline recall target cannot be met as measured.**
  - The offline mock cites only the first retrieved URN (`model_client.py:578-585`).
  - My computed ceiling is 56.1% when a law object ranks first, and 91.4% with an oracle choice of a single object. 48 of the 60 answer cases expect two or more provisions.
  - Only 2 of the 64 questions name a provision. The vector lane is off offline (`real_corpus.py:363`, `reasoning_engine.py:43-49`).
  - → **1A (recommended):** AC4 target becomes `expected_in_retrieved >= 0.85` (baseline 0.725). Keep `provision_recall_mean` as a no-regress ratchet.
  - → 1B: make the offline mock cite every retrieved object that holds an expected label, then re-baseline.
- **P2 [T4] The verify step does not fail below 85%.**
  - `check_gates` only compares against the baseline (`real_corpus.py:331-335`), so a run at 50% exits 0.
  - T4 also lists the baseline file, and `--write-baseline` accepts a regression (`real_corpus.py:506-518`).
  - → **2A:** add `--min-recall` (or a pytest) that asserts the AC4 number. Write the baseline only after that passes. Put the before and after numbers in the PR.
- **P3 [T2, T4, T7] The deployed backend has neither `provisions.json` nor any lane field.**
  - `Dockerfile:21-22` copies `src` only, and `corpus_contract.py:31-32` reaches outside the image for the law file.
  - No layer exists in `stored_object_schema.json` or `models.py`.
  - → **3A:** read `body.provision` and `body.in_force_from` from the stored law objects (`build_knowledge_objects.py:194`), filter the lane on `source_credibility`, exclude objects missing it, and fail `/health/ready` if they are absent. Add the Dockerfile and `models.py` to the file lists as needed.
  - → 3B: copy a pinned `provisions.json` into the image.
- **P4 [T7] The consumer check is self-declared** (`spec.md:74`). There is no saralprivacy.com origin (`api_service.py:42-51`), and `*.vercel.app` is allowed (`:62`).
  - → **4A:** one API key per consumer in env, checked with `compare_digest` as `require_admin` does (`:180`), with per-key quotas.
  - T7 then goes to tier1 with sd-security at review.

### Majors
- **P5 [T3/T4] Two tasks edit one file in parallel.** Both depend only on T2 and both edit `reasoning_engine.py` (plan.md:51-52, 61-62). T3 does not need T2. → **T3 `depends_on: none`; T4 `depends_on: T2, T3`.**
- **P6 [T4] One task does three jobs.** It fuses retrieval, filters the lane, adds start-date status and threads `as_of_date` (complexity 7, plan.md:58-68). `query()` and `retrieve_context()` take no `as_of_date` (`reasoning_engine.py:88, 267`). → **Split out T4b:** a start-date status function plus `as_of_date` threading (AC6), which also replaces the `Date:` prompt line (`reasoning_engine.py:232`).
- **P7 [T4] Tuning on the test set.** The plan tunes "RRF weights" on the same 64 cases it is scored on (plan.md:66-67). The refusal baseline rests on 4 cases, so one flip moves it 25 points, and the mock answers whenever any context exists. → **No tuning:** use k=60 with equal weights, put exact hits first, and fuse only candidates above the BM25 `MIN_COVERAGE` floor.
- **P8 [T4] Whether Answer objects count as law lane is undecided**, and that decides P1's ceiling. → **Question for Dilip.**
- **P9 [T1] The task points at the wrong file and is too narrow.**
  - `publishing_agent.py` validates against `knowledge_object_schema` (`:20, :59`). It does not shape the output.
  - Evidence hashes are page-chunk hashes (`structuring_agent.py:59`), and the contract wants the whole-provision `chunk_sha256` from a gazette `source_urn` (`corpus_contract.py:95-110`).
  - Any non-gazette source fails until official-sources T3 lands.
  - → **Name a `to_stored_row()` mapper, limit the fixture to gazette sources, and add `test_factory.py` and `test_reasoning_pipeline.py` to verify.**
- **P10 [T5] False positives, a needless dependency, and a check that already exists.**
  - "Legitimate interest" in a correct negation gets flagged.
  - `depends_on: T4` is not needed, since `guardrails.py:106` already fails closed.
  - → **Reuse the `build_knowledge_objects.py:355-358` pattern with the asker-echo and negation exceptions.** Define the 6-hour regex (tied to a DPDP Rule and with no CERT-In). Set `depends_on: none`.
- **P11 [T7] Files are missing.** `reasoning_engine.py` (`as_of_date`), `tracer.py` (no `trace_id`, `:55-61`), the response model (existing `citations` collides, `api_service.py:218-224`) and a `JSONResponse` for the 503 body. → **Add them, and wrap `post_query`.**
- **P12 [T6] The plan has no way to read YAML.**
  - The wiki has no YAML parser (`package.json:18-32`, nothing in node_modules).
  - The registry sits outside the wiki dir, and the wiki Dockerfile does `COPY . .`.
  - → **Add a pinned `yaml` dependency (`package.json`, `package-lock.json`) and a `virtual:sources` id.** Fail the build on a missing file or an invalid entry (mirror `_check_entry`). Only `[]` should produce the empty state.
- **P13 [T6/T6b] Nav file is not listed.** The public nav is `src/components/marketing/PublicShell.jsx:20-25` and `tests/navigation.test.js:28` checks it. Neither is listed, and `App.jsx:11` `import.meta.glob` must change. → **Add them.**
- **P14 [T6/T6b] AC10's "with entries" case is never built.** The verify step builds only the real, empty registry. → **Add an `OFFICIAL_SOURCES_FILE` override and a fixture registry.** The test renders both cases.
- **P15 [T6/T6b] Field mapping is undefined.** "issuer" is really `authority` (a code), `issued_on` is optional, and hashes are null until fetched. Which `kind`s count as developments, and how superseded entries show, are not said. → **Write the mapping into the plan notes.** Suggested: /updates shows everything except act and rules, newest `issued_on` first, undated last.
- **P16 [T6] The human gate is described wrongly.** `fetch` only fills hashes into existing entries (`official_sources.py:459-472`), so Q2 as worded fills nothing. → **The gate becomes "Dilip writes entries, then runs fetch".** Ship both routes noindex and outside the sitemap and nav until at least one entry exists.
- **P17 [T8] The human gate is not modelled, and a dependency is needless.** The hash needs Q3 approval, and T4 is not needed to write data. → **T8a:** draft cases plus a validity test, no dependency, start on day one so Q3 runs alongside the build; keep the cases disjoint from the 64 golden cases. **T8b:** freeze the hash, gated on Q3.
- **P18 [T9] Files are missing.**
  - `ModelClient.__init__` takes no arguments and picks a provider from env; Gemini's model is hard-coded (`model_client.py:36, 213, 299`).
  - No models config is listed.
  - `--live` refusing without `--max-cost-usd` has no test.
  - → **Add a per-instance model selector, `evals/slm_models.yaml` and a cost-cap test.** Reuse `MeteredModelClient`. Retrieve once, store the prompt, and send it to each model. Make `depends_on: T4, T8b` explicit. Q4 gates `--live` only.
- **P19 [T8/T9] Not in CI.** release-gate.yml runs only named eval files (`:66-72`). → **Add `test_slm_benchmark.py`, `test_slm_bakeoff.py` and `slm_bakeoff.py --dry-run` to `.github/workflows/release-gate.yml`** (a file for T8 and T9).
- **P20 [all] No regression run.** → **Append the full backend `python -m pytest -q -p no:cacheprovider`, or `npx vitest run`, to every verify step.** Also run `validate_chain.py`, which spec.md:138 requires.
- **P21 [chain] No evals file.** The status says "evals pending" and there is no `specs/dpdpa-wiki-platform/evals.md`. T1, T4, T5, T7 and T8 are tier1. Under the build rules, Dilip approves the evals, plus a mockup for /updates and /sources, before the build. → **Write evals.md before T1.**

### Minors
- P22: intent.md:84, A2 validates by T4, not T3.
- P23: T6 and T6b share one loader and AC10. Merge them, or keep T6b only for the component.
- P24: T4 cost. The keyword lane scans the whole table every query (`reasoning_engine.py:155`). Cache a BM25 index by `system_time` before measuring the 300 ms budget.
- P25: T2 test cases. Add "Section 43A of the IT Act" (must not match S43) and Hindi forms.
- P26: say whether /updates retires the workspace `ChangesFeed`.
- P27: the T9 dry-run scorecard should label latency and cost as estimates.

## Design (/updates, /sources)
- Scores: hierarchy 5, states 4, type 6, colour 7, spacing 7, feedback 5, copy 4, accessibility 5. The average is 5.4, so the design goes back before build.
- Details and fixes are in spec-review.md, under "Design mode".
- Main gaps:
  - Undesigned states: unfetched, undated, superseded, zero filter results, invalid registry.
  - The empty-state copy exposes the pipeline ("fetched").
  - Raw authority codes are shown.
  - The filter control has no label or no-JS behaviour.

## Suggested order
1. Start now: T3, T2, T8a, T4b and T6 (built against fixtures).
2. Then T4 with the re-aimed AC4.
3. Then T5 and T7.
4. T9 after Q3 and Q4.
5. Separately, Dilip writes the registry entries and runs fetch.

## Unresolved (Dilip decides)
P1–P21 above, chiefly:
- **P1:** which metric AC4 targets.
- **P8:** whether Answer objects are law lane.
- **P4:** the auth model for `/v1/ask`.
- **P16:** whether the empty pages go live.

## Appendix (confidence 5–6)
- The Vercel build may not see `../../sources`. The project's "include files outside root" setting was not visible to me; Vercel's default includes them.
- Per-consumer quotas may need a shared store if the backend runs more than one worker. The worker count was not visible.
- The 8 s p95 target has no measured baseline, so it is unclear whether it is achievable.

## Dropped
- PR #9's 71% and the qwen2.5:3b results are not in the repo. They are outside this review.
- "validate_chain.py path unknown": it exists and passes.
- The workspace AskIntelligence calling the API does not contradict "public pages call no API".
