# EGM review: implementation plan (pass 2, stage 9)

**Target:** `specs/wiki-v2-question-first/plan.md`, the whole file (context: spec.md, evals.md)
**Date:** 2026-12-22
**Reviewers (zero-context):** implementation-readiness, codebase-details
**Verdict:** not ready to execute. The anchors are mostly right: the named files, helpers, npm scripts and tests exist, and every AC is assigned to a task. But two evals cannot pass as planned, and several tasks leave design choices to the implementer.
**Summary:** 2 Blockers, 9 Majors, 9 Minors.

Paths in evidence are under `deployments/dpdpa-wiki/` unless stated. Task line ranges used below: T1 33-43, T2 45-56, T3 58-68, T4 70-80, T5 82-92, T6 94-104, T7 106-116, T9 118-127, T8 ~129-137.

---

## Blockers

### B1. T5's term-matching rule cannot produce E6
* **Lens:** implementation-readiness, codebase-details
* **Lines:** 82-92 (T5)
* **What is wrong:** T5 says "whole-word match, case as in the glossary". On S8, that rule also matches Board, processing, prescribed, person, personal data, data, Data Protection Officer and Act. E6 expects exactly five terms. The plan has no rule for:
  * overlapping terms (longest match);
  * generic words (data, she, gain, loss, proceeding);
  * the four Rule 2 terms, of which "Act" matches almost every page;
  * the S2 and R2 pages, which would list their own definitions.

  The "Board"/"onboard" example proves nothing: a case-sensitive "Board" can never match "onboard".
* **Evidence:** `src/data/law/provisions.json:386`; `src/data/law/glossary.json` (28 entries from Section 2 and 4 from Rule 2); evals.md E6.
* **Fix:** Write the matching rules into T5 and reuse `listGlossary()` and `getTerm()` (`src/lib/law.js:293-299`). Link each term to its /glossary/<slug> page.

### B2. T6 leaves the old questions on the /learn module pages, so E8 fails
* **Lens:** implementation-readiness, codebase-details
* **Lines:** 94-104 (T6)
* **What is wrong:** AC8 and E8 say the old `questions` list is "not shown anywhere". `topQuestions` reads `getProvision(label)?.questions`, and Module.jsx renders the result on every module page. No task lists `module-build.js`, `modules.js` or `Module.jsx`. `questions` is also still in BODY_FIELDS.
* **Evidence:** `src/lib/module-build.js:244, 268-280`; `src/lib/modules.js:58`; `src/components/screens/Module.jsx:50, 76-80`; `scripts/vite-content.mjs:37`; `scripts/sync-law.mjs:155`.
* **Fix:** Add a step that removes the field at its source (sync-law or BODY_FIELDS), with module pages in its file list and a verify step that greps the built /learn pages.

---

## Majors

### M1. Existing tests assert the old behaviour, and no task rewrites them
* **Lens:** both
* **Lines:** 58-127 (T3, T4, T6, T7, T9)
* **What is wrong:** Each task's own verify step will fail on these tests unless the plan names the edits:
  * `tests/provision-pages.test.js:82-83` requires "Questions people ask about this provision" and every R7 `questions` entry. This conflicts with AC8.
  * `tests/provision-pages.test.js:115-120` requires "Plain-language note pending" on every page. This conflicts with AC9.
  * `tests/home.test.js:9-17` requires the hero to link /learn/what-is-dpdpa and /act. This conflicts with the new home page.
  * `tests/provision-pages.test.js:122-134` (/act links /act/schedule, plus the chapter titles) and `tests/provision-seo.test.js:70-78` (CollectionPage and BreadcrumbList on /act) limit what T7 can change.
  * `tests/bundle-budget.test.js:102-106` asserts that "/" ships no gazette text, which situations.json breaks.
* **Fix:** List each assertion under its task as "delete" or "rewrite to".

### M2. T3 does not specify the home page structure, and its hydration approach puts CLS at risk
* **Lens:** both
* **Lines:** 58-68 (T3)
* **What is wrong:** T3 does not say:
  * whether the picker replaces the hero h1 (`homeContent.js:14`, `Home.jsx:117-132`), which matters because AC13 requires one h1;
  * which existing sections stay (Journeys, Resources, Course, Readiness, Trust, FAQ, Capture) and in what order;
  * which situation is selected first;
  * what the control element is (buttons with `aria-pressed`);
  * what heading level each situation uses.

  The note "script hides all but the chosen one" means five sections render and then four collapse after hydration, a layout shift against AC15's CLS limit of 0.05 or less.
* **Fix:** Name the default situation. Use the `hidden` attribute with a `<noscript>` unhide rule, or a CSS-only pattern. Write out the section list.

### M3. T3 does not decide what a line from an Act section shows for its start date
* **Lens:** both
* **Lines:** 18-19, 58-68 (T3)
* **What is wrong:** LawLine "reuses commencement()", which returns null for every Act section. Act sections make up 7 of the 11 lines in situations.json (S8, S12, S6, S5, S9). AC1 asks for start-date text on every line, while AC11 says sections get no date.
* **Evidence:** `src/lib/law.js:173-180`; `tests/provision-pages.test.js:43`.
* **Fix:** State in T3 that an undated line shows nothing, matching its provision page. Update the spec's AC1 wording to match.

### M4. T1 does not settle the question order, and the spec and code disagree on it
* **Lens:** both
* **Lines:** 33-43 (T1)
* **What is wrong:** The spec says "most-cited first, then title". The builder puts the answers that cite the fewest provisions first, and a test locks that in. The `read_with` tie-break (document order) is not written down.
* **Evidence:** `scripts/build-reader-index.mjs:55-58, 61`; `tests/reader-index.test.js:62`; `spec.md:98-99`.
* **Fix:** Pick one order and update the spec, or the code and its test.

### M5. E11's "fixed date" has no mechanism, and T4 and T9 verify against a stale build
* **Lens:** implementation-readiness
* **Lines:** 70-80 (T4), 78, 126
* **What is wrong:** `home.test.js` reads the prerendered `dist/`, and BUILD_DAY is `new Date()` at build time, so E11 (142 days to go on 2026-12-22) passes only on that day. The verify steps run `npx vitest run tests/home.test.js` without `npm run build` first, so they test whatever build was made last. T4 also gives no day-count helper and no rounding rule; `isInForce` uses UTC midnight (`dates.js:16-19`), and the band should use IST.
* **Evidence:** `scripts/vite-content.mjs:43`; `src/lib/useToday.js:3`; `tests/helpers/dist.js`.
* **Fix:** Add a BUILD_DAY env override, or unit-test WhenBand with an injected date. Prefix the verify steps with `npm run build`.

### M6. The release gates for legal and trust claims are not in the plan
* **Lens:** implementation-readiness
* **Lines:** 70-104 (T4, T6)
* **What is wrong:**
  * Spec R2 and Q2 block "Read it with" until Dilip's 30-pair review (A2), and allow shipping only the sections that pass. No step runs that review or turns the panel off for a section.
  * R3 and A3 require the three Rule start dates to be checked against Rule 1 before release, with the band held back if any is wrong. No task does that check.
* **Fix:** Add a step that drops `read_with` for failed sections from reader-index.json, so no flag is needed. Add a pre-release task to check the Rule 1 dates, with Dilip's sign-off recorded in the ledger.

### M7. T2's gate is underspecified, and part of it already exists
* **Lens:** both
* **Lines:** 45-56 (T2)
* **What is wrong:** T2 does not specify:
  * the test hook (`CHECK_SITUATIONS_FILE`);
  * the exact failure messages, which `tests/situations.test.js` already asserts ("situation breach: quote is not in S8", "line names unknown provision S99", "label missing or over 40", "duplicate id");
  * the whitespace and quote normalisation;
  * how a mid-sentence quote is detected (the code uses `/^[a-z(]/`, `SituationPicker.jsx:18`);
  * the source of the five situations, though a draft exists at `.sd/reimagine/situations.json` and a committed copy at `src/data/law/situations.json`.

  T2 still says "blocked on Q1", which was resolved on 2026-12-22. The spec's example quote, with its literal "…", would fail the gate (`check-citations.mjs:104`).
* **Fix:** Point T2 at the existing block (`check-citations.mjs:82-109`) and its test. Mark what is done.

### M8. T7 leaves the /act map's interaction open
* **Lens:** both
* **Lines:** 106-116 (T7)
* **What is wrong:** AC10 needs every section to be a plain link, and also needs "picking" a section to show a panel without leaving the page. The plan does not say what the second control is (a button, `preventDefault`, or focus), where the panel renders, what shows before any pick, or how the 44 px and 375 px limits hold for 44 sections. It does not say whether the Schedule stays (tests require it), whether ACT_INDEX_TITLE or the h1 change, or what a section shows when it has no reader-index entry: the index has 48 entries for 75 provisions, and the rule is "never invent a count". /act already renders the chapters (`ProvisionIndex.jsx:26-52`), so T7 should extend ActIndex rather than build a new ActMap.

### M9. T8's design gate cannot be reproduced, and the browser checks belong to no task
* **Lens:** both
* **Lines:** ~129-137 (T8)
* **What is wrong:** The verify step runs `bash ~/.claude/skills/sd-design/scripts/gate.sh http://127.0.0.1:4173/`, a script outside the repo, against a `vite preview` server it never starts. The E2 checks (click, tap, Enter, `aria-pressed`, focus) and E10's browser check are not in any task's verify step. No test in `tests/` covers AC14 (375 px, 44 px targets, contrast).
* **Fix:** Start the preview server in the command. List E2 and E10 under T3 and T7. Record the AC14 results as manual evidence.

---

## Minors

| # | Lines | Finding | Evidence |
|---|---|---|---|
| m1 | T5-T7 | The plan does not say how glossary, reader-index and situations reach the browser (static import or `virtual:law/<label>` chunk). A static import of reader-index.json puts all 48 entries into the screen chunks measured by the bundle-budget test. | `law.js:9-13`; `vite-content.mjs:36-37, 84-90`; `bundle-budget.test.js:79-100` |
| m2 | 127 (T9) | The quoted "Breach response · up to ₹200 crore" string does not exist. The title is "Breach response" and the meta is "Rule 7 · up to ₹200 crore". Say whether the card or only the amount goes. The ₹ amounts in the FAQ (196) stay, and the T9 test must not catch them. "Bi-temporal" is TRUST.points[2]. | `homeContent.js:86-91, 196, 235` |
| m3 | T3/T4/T9; T5/T6/T7 | Tasks edit the same files (Home.jsx and home.test.js; Provision.jsx, law.css and provision-pages.test.js), and T4 and T9 have `depends_on: none`. Order them. | plan.md |
| m4 | 8, T1, T2 | Statuses are stale. build-reader-index.mjs, reader-index.json, situations.json, both tests, SituationPicker.jsx, WhenBand.jsx and the gate already exist, but T1 and T2 say "todo". | worktree |
| m5 | whole plan | No branch (`feat/wiki-v2-question-first`) or rollback is stated in the plan; rollback exists only in `intent.md:101-104`. | plan.md |
| m6 | order | T8 is listed after T9. | plan.md |
| m7 | T4 | It does not say which records feed the band (kind rule or rules-schedule with `in_force_from`; there are 30). WhenBand re-derives in-force status rather than reusing `commencement()`. | `WhenBand.jsx:27` |
| m8 | T6 (E8) | Compare old against new questions by Q-id, not title. "What is the DPDP Act 2023?" is in both lists on S1. | `provisions.json:39`; `reader-index.json:13` |
| m9 | T6 | Staleness: `--check` runs only in vitest, and the hash covers gzip bytes, so recompressing unchanged content flips it to stale. Hash the decompressed content. | `build-reader-index.mjs:82`; `reader-index.test.js:19` |

---

## Verified correct (no action)
- `commencement()`, `displayLabel()`, `CHAPTERS` (9), `listGlossary()` and `getTerm()` are in `src/lib/law.js`. `useToday` is in `src/lib/useToday.js`.
- Home.jsx, Provision.jsx, ProvisionIndex.jsx (shared by /act and /rules), homeContent.js, home.css and law.css exist.
- The tests home, provision-pages, provision-seo, navigation, bundle-budget and smoke exist. vitest includes `tests/**/*.test.js`.
- `npm run build` runs check:citations first, so the gate fails the build. sync-law.mjs is the hand-run precedent.
- `../../evals/corpus/answer_kos.jsonl.gz` resolves. The builder reads `a.body.cited`. S7 carries the old breach question (Q-00022). /act is in publicRoutes (`seo.js:281`).
- `~/.claude/skills/sd-design/scripts/gate.sh` exists.

**Not checked:** the contents of the gzipped answers corpus. They were checked indirectly through reader-index.json (511 answers; S8 has 106).
