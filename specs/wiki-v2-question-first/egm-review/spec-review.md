# EGM review: feature spec (pass 1, stages 5-8)

**Target:** `specs/wiki-v2-question-first/spec.md` (context: intent.md, plan.md, evals.md)
**Date:** 2026-12-22
**Reviewers (zero-context):** design, codebase-details, zoom-out, comprehension, structural
**Scope rule:** intent goals, non-goals and evals E1-E15 are owner-approved and were not reopened.
**Summary:** 2 Blockers, 11 Majors, 14 Minors.

Paths in evidence are under `deployments/dpdpa-wiki/` unless stated. The worktree already holds part of the build: `scripts/build-reader-index.mjs`, `src/data/law/reader-index.json`, `src/data/law/situations.json`, `tests/reader-index.test.js`, `tests/situations.test.js`, `SituationPicker.jsx`, `WhenBand.jsx`, and a situations block in `scripts/check-citations.mjs`. Several findings are drift between the spec and that code.

---

## Blockers

### B1. The defined-terms rule cannot produce E6, and 4 terms are not from Section 2
* **Lens:** codebase-details, design, zoom-out, comprehension (four reviewers found this on their own)
* **Lines:** 107-108, 192-198 (AC6)
* **What is wrong:** AC6 says to match terms "whole word, as written in the glossary". Run against S8's text, that rule matches about 13 terms. E6 expects exactly 5 (Data Fiduciary, Data Principal, Data Processor, personal data breach, specified purpose). The extra matches include Board, Data Protection Officer, personal data, processing, prescribed, person, data and Act ("this Act"). The spec has no rule for:
  * overlapping terms ("personal data breach", "personal data", "data");
  * a stop list for generic words (data, person, she, gain, loss, State, child);
  * the S2 and R2 pages, which would list their own definitions.

  Line 107 says "the 32 definitions, each verbatim from Section 2", and AC6 says "its Section 2 clause". Four of the 32 come from Rule 2: Act, techno-legal measures, user account and verifiable consent. Under the current rule, the term "Act" would match almost every page and show a Rule 2(a) definition labelled as a Section 2 clause.
* **Evidence:** `src/data/law/provisions.json:386` (S8 text); `src/data/law/glossary.json` R2 entries (~199-224), whose clause field reads "Rule 2(x)"; evals.md E6.
* **Fix:** State the rules: longest match wins; Rule 2 terms appear only on Rules pages, or "Act" is excluded from matching; add an explicit stop list or a per-term "linkable" flag. Then correct the count on line 107.

### B2. AC8 says "not shown anywhere", but the /learn module pages still render the old questions
* **Lens:** design, codebase-details, zoom-out
* **Lines:** 212-214 (AC8)
* **What is wrong:** The mis-tagged `questions` list (the G6 problem) also reaches every `/learn/<module>` page. No part of the spec scope, and no plan task, covers that path, so AC8 and E8 fail as written. `questions` also stays in BODY_FIELDS, so it keeps shipping in every provision chunk.
* **Evidence:** `src/lib/module-build.js:244, 268-280` (`topQuestions` reads `getProvision(label)?.questions`); `src/lib/modules.js:58`; `src/components/screens/Module.jsx:50, 76-81`; `scripts/vite-content.mjs:37`; `scripts/sync-law.mjs:155` writes the field.
* **Fix:** Fix it at the source. Stop `sync-law.mjs` from writing `questions`, or drop the field from BODY_FIELDS, and reroute or remove the module consumer. Name the module pages in scope. The other option is to narrow AC8 to "provision pages", which would leave G6 half-fixed.

---

## Majors

### M1. Act sections have no start date, but every situation line must show one
* **Lens:** all five reviewers
* **Lines:** 13-14, 105, 161-162 (AC1), 178-183 (AC4), 236 (AC11)
* **What is wrong:** Line 14 and AC1 say each line carries "its start date", and the contract example is S8. But every Act section has `in_force_from: null`, and AC11 says "the Act's sections are not given a date". In `situations.json`, 7 of the 11 lines are Act sections.
* **Evidence:** the provisions.json meta note reads "Act commencement dates are not in the verified ground truth; Act provisions carry in_force_from: null"; `src/lib/law.js:173-175` (`commencement()` returns null); `tests/provision-pages.test.js:43`; `SituationPicker.jsx:26` already renders the date only when one exists.
* **Fix:** Reword to "the start date where the law file has one (Rules and Schedules)". Say that an undated line shows the same as its provision page, which is nothing.

### M2. "Today" in the countdown band is undefined for a static build
* **Lens:** structural, design, comprehension
* **Lines:** 26-27, 114-115, 183, 234-236 (AC11)
* **What is wrong:** The spec does not say whether "today" means build time or the visitor's clock. It does not say what the HTML shows without JavaScript, or which time zone applies. The prerendered count is fixed on build day, so no-JS readers and crawlers see a wrong number until the next deploy, which clashes with the Never rule "invent a count". `isInForce` compares against UTC midnight, so IST readers are a day off between 00:00 and 05:30. E11 pins 2026-12-22, but the spec gives no way to inject that date.
* **Evidence:** `src/lib/useToday.js:3`; `scripts/vite-content.mjs:43` (BUILD_DAY = `new Date()`); `src/lib/dates.js:16-19`.
* **Fix:** Define the reference time zone (IST). Make the static HTML show the absolute date, or "as of <build date>". Name the date-injection hook used for E11.

### M3. The order of the questions list is ambiguous and contradicts the committed builder
* **Lens:** codebase-details, design, zoom-out, comprehension, structural
* **Lines:** 98-101
* **What is wrong:** "Most-cited first, then title" has three possible readings. The builder does the opposite of one of them: it puts the answers that cite the fewest provisions first, and a test locks that in. `read_with` says only "highest count first", with no tie-break, and ties exist (S2: S3 and S8 both at 6).
* **Evidence:** `scripts/build-reader-index.mjs:55-58` ("Focused answers first (fewest provisions cited)"), `:61` (ties broken by document order); `tests/reader-index.test.js:62`.
* **Fix:** Write both orderings down exactly, matching the code, including the tie-breaks.

### M4. The picker's starting state is undefined, and the hide-after-hydration approach puts CLS at risk
* **Lens:** design, comprehension
* **Lines:** 11-15, 164-169 (AC2), 259-264 (AC15)
* **What is wrong:** No default situation is named, so "replace the shown ones" in AC2 has nothing to replace at first. To avoid a hydration mismatch, the page would render all five situations and then collapse four of them, which shifts the layout against the CLS limit of 0.05 or less. The spec also does not say whether the chosen situation is put in the URL, or whether changes are announced (`aria-live`).
* **Fix:** Name the default. Prerender it visible, give the others the `hidden` attribute, and add a `<noscript><style>` that unhides them, or use a CSS-only pattern. Add this as a rejected or chosen alternative.

### M5. "Read it with" can "ship off", but the spec gives no mechanism
* **Lens:** structural, zoom-out, comprehension
* **Lines:** 139 (R2), 200-206 (AC7), 222-228 (AC10), 281 (Q2)
* **What is wrong:** Under intent A2 if_wrong, the panel ships "only for sections that pass, or not at all". The contract has no field for that. E7 requires that S8 lists R7, R13 and R6 regardless of the review. AC10 shows "Read it with" on /act unconditionally.
* **Fix:** Make it data-driven: leave `read_with` out of reader-index.json for sections that fail the 30-pair review. AC7's "no panel when none" then covers it with no flag. Say that /act follows the same data.

### M6. Nothing keeps reader-index.json in step with the checked answers
* **Lens:** structural, design, zoom-out, comprehension
* **Lines:** 82-96, 109-111, 153
* **What is wrong:** `built_from.answers_sha256` is recorded, but no AC compares it with the corpus. The script is described only as "a local script", with no name and no trigger. `--check` runs only in vitest, and only where the repo-root corpus exists; the Vercel build never runs it. The hash covers gzip bytes, so re-compressing unchanged content (the gzip header mtime) marks the index stale. There is no drift row in Risks.
* **Evidence:** `package.json:8`; `tests/reader-index.test.js:19`; `scripts/build-reader-index.mjs:82`.
* **Fix:** Name `scripts/build-reader-index.mjs`. Hash the decompressed content. Make the vitest `--check` part of AC13's "full suite passes". Add a risk row.

### M7. The UX flow says "taps a defined word", which AC6 does not cover
* **Lens:** structural, design, comprehension
* **Lines:** 45 (UX flow), 192-198 (AC6)
* **What is wrong:** Inline tap-to-define has no AC and no eval. Inline buttons in running gazette text also cannot meet AC14's 44 px targets, and would break the byte-for-byte `clauseLines()` rendering (`src/lib/law.js:184-191`).
* **Fix:** State that terms are interactive only in the panel, and align line 45 with that.

### M8. The trust boundary is stated three ways, and two contract fields are unused and unchecked
* **Lens:** comprehension, design, zoom-out, codebase-details
* **Lines:** 67-69, 77, 111, 118, 150
* **What is wrong:** Line 111 allows "question titles, counts and provision labels" across the boundary. Line 118 allows "titles and their verbatim evidence", and line 150 allows "titles and counts". Situation quotes are hand-picked and checked against provisions.json, not against answer evidence. `question` and `answer_urn` are required fields, but no behaviour displays them (NG5 rules out answer pages). No gate checks them either, so the rule "`question` = the answer's title, unchanged" is unenforced.
* **Evidence:** `scripts/check-citations.mjs:101-106`.
* **Fix:** Use one boundary sentence. Either drop the two fields or say where they render, and check them in `build-reader-index --check`.

### M9. The verbatim-quote contract has gaps, and its own example would fail the gate
* **Lens:** codebase-details, design, comprehension
* **Lines:** 70, 78-80, 171-176 (AC3)
* **What is wrong:**
  * The example quote ends in a literal "…". The gate compares after collapsing whitespace, so that quote would fail the build.
  * "Whitespace may differ" does not cover non-breaking spaces, curly against straight quotes, or the gazette's "–" dashes.
  * The spec does not say how "mid-sentence" is detected; the code uses `/^[a-z(]/` in `SituationPicker.jsx:18`.
  * There is no outcome for an empty `lines` array, a quote that matches twice, a quote spanning two subsections, a duplicate id, or a label over 40 characters. Duplicate ids and long labels are enforced in tests/situations.test.js, but the spec does not say so.
* **Evidence:** `scripts/check-citations.mjs:104`; `provisions.json:386` ("does not– –", "X’s").

### M10. Nothing checks the quality of the new question lists, so G6 can come back
* **Lens:** design
* **Lines:** 98-99, 137-143 (Risks)
* **What is wrong:** A2's 30-pair review covers only the "Read it with" pairs. The questions come from `body.cited`, which includes incidental citations. The committed index already lists "Are appellate tribunals specific to India?" under S2.
* **Evidence:** `src/data/law/reader-index.json:24`.
* **Fix:** Add a risk row and a review step for questions, or count only an answer's primary citations.

### M11. Several stated requirements have no eval
* **Lens:** structural
* **Lines:** 150-153 (Boundaries), 266-270 (Non-functional)
* **What is wrong:** These have no check: "build time grows by under 10 seconds" (and whether the reader-index script's run counts), "no new cookies or storage", "no runtime network requests beyond today" (E15 checks only size and LCP), and "no 'soon' label for a feature with no plan" (NG3).
* **Fix:** Add checks to existing tests where they are cheap, or record each one as checked by hand at the design gate.

---

## Minors

| # | Lines | Finding | Evidence |
|---|---|---|---|
| m1 | 238-243 (AC12) | The ₹ amount sits in the card's meta line, not its title, so E12 passes on today's code. E12 also skips "Rs" and "crore" and the phrase "see what applied when". The ₹ amounts in the FAQ should be declared out of scope. | `src/data/homeContent.js:89, 196, 235` |
| m2 | 22-24, 222-228 (AC10) | /act already renders 9 chapters and links every section. Frame the work as adding a panel to ActIndex. The Schedule is not mentioned, though a test needs /act to link /act/schedule. E10's "9 chapter headings" sits beside the Schedule's h2. ACT_INDEX_TITLE and the h1 are not addressed. | `ProvisionIndex.jsx:26-52, 94`; `law.js:251`; `provision-pages.test.js:127-129` |
| m3 | 115, 82-101 | "Nothing is fetched at run time" is inaccurate, because provision chunks are dynamic imports. The spec does not say where reader-index.json is bundled. A static import puts every provision's questions into the screen chunks and counts against AC15. Deliver each entry through the `virtual:law/<label>` chunk instead. | `law.js:83-95`; `vite-content.mjs:36-37, 84-90` |
| m4 | 259-264 | An existing test asserts that the scripts on "/" carry no gazette text. situations.json breaks that on purpose, so the spec should say the invariant changes. | `tests/bundle-budget.test.js:102-106` |
| m5 | 212-214 (E8) | A checked-answer title can equal an old tag ("What is the DPDP Act 2023?" on S1), so E8 needs to compare by Q-id. | `provisions.json:39`; `reader-index.json:13` |
| m6 | 249 (AC13) | "All tests pass" hides required rewrites: provision-pages 82-83 and 115-119, and home 9-16. No site-wide one-h1 test exists; only `privacy.test.js:37` checks one page. | tests/ |
| m7 | 1-7 | The standard's Problem Statement and Goals sections are missing. G1-G6 are used as `traces:` targets but are not restated. | feature-spec-standard |
| m8 | 279-283 | The intent's leading measure (the hallway test, A4) has no AC, eval or open question. | intent.md |
| m9 | 279-280 (Q1) | Q1 is resolved but still listed as blocking AC1 and AC5. | spec.md |
| m10 | 140, 152, 189, 262 | Undefined names: "citation gate", "design gate", "bundle-budget test", saralprivacy-legal-gate, URN scheme, LCP, CLS. "The existing budget" gives no figure (200 KB gzipped). | spec.md |
| m11 | 76, 187 | The five situation labels are not listed in the spec. They exist only in situations.json and the evals ledger, and they match. | `src/data/law/situations.json` |
| m12 | 78, 182, 203-206, 236 | Label format and display label are undefined. It is unclear whether AC6-AC9 cover all 75 provisions or only the 44 sections. "Schedules" first appears in AC11. | spec.md |
| m13 | 120-132 | The Alternatives section covers product choices only. Add the technical ones: hidden attribute against collapse after hydration, static import against virtual chunk, and the matching strategy. | spec.md |
| m14 | (reuse) | The terms panel should link to the existing /glossary/<slug> pages. LawLine's cite row duplicates ProvisionLink. WhenBand re-derives in-force status rather than calling `commencement()`. The new situations section in check-citations needs a header note. | `law.js:293-303`; `DecisionAid.jsx:148-160`; `WhenBand.jsx:27`; `check-citations.mjs:1-13` |

---

## Verified correct (no action)
- 75 provisions: 44 sections in 9 chapters (CHAPTERS), 23 rules, 7 schedules. No provision has a note, so "pending" shows 75 times.
- The three Rule start dates are 2025-11-13, 2026-11-13 and 2027-05-13. 2026-12-22 to 2027-05-13 is 142 days.
- reader-index: 511 answers; S8 has 106, with read_with R7 17, R13 14 and R6 11. Each provision has at most 5 questions and 3 read_with entries.
- The sitemap has 129 URLs. `npm run build` runs check:citations first. A 200 KB bundle-budget test exists.
- `commencement()`, `displayLabel()`, `CHAPTERS` and `useToday` exist with the assumed meaning.
- Every AC maps to exactly one eval (AC1-AC15 to E1-E15).

**Not checked:** the contents of `evals/corpus/answer_kos.jsonl.gz` (gzip; no reviewer had a shell). They were checked indirectly through reader-index.json and its test.
