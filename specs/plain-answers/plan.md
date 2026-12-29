# Plan: plain answers for the public

**Status:** in-progress (approved by Dilip, 2026-12-27)
**Spec:** ./spec.md
**Date:** 2026-12-27

## Architecture

Static pages, as today. Paths below are under `deployments/dpdpa-wiki` unless they start with
`.github/` or `specs/`.

- Answer records live in `src/data/answers/*.json`.
- `src/lib/answer-passages.js` turns a citation into its passage. It is pure: no `law.js`, whose
  `virtual:law` import Node cannot load. It uses `unitsOf` (`src/lib/units.js`) for numbered
  sub-sections, the glossary for the Section 2 definitions, the whole text for Section 34, and
  a clause splitter based on `clauseLines` (`src/lib/law.js`). It drops a trailing `CHAPTER …`
  heading (Sections 28 and 34 end in one).
- `scripts/build-answer-passages.mjs` writes `src/data/answers/passages.json`, because the browser
  bundle leaves provision text out. `--check` fails when the committed file is out of date, as
  `build-situation-lines.mjs` does today.
- `src/lib/answers.js` works out the status lines from fixed templates and the law record's dates.
- `scripts/check-answer-approval.mjs` holds the fingerprint (SHA-256, Node only).

Code anchors on the desired flow:

- "sees a search box and six questions" → `src/components/screens/Home.jsx`, `src/components/home/Search.jsx`
- "reads the answer" → `src/components/screens/Question.jsx`
- "chooses a label" → `src/components/law/LawPanel.jsx`
- "For organisations" → `src/components/screens/ForOrganisations.jsx`, with today's `SituationPicker.jsx`

Reused as they are: `PublicShell`, `WhenBand`, `SituationPicker`, `headFor` and the prerender.
`SearchOverlay.jsx` is the workspace's search over live data and is not reused.

## Decisions

- The approved mockup's text is the starting wording. Its `build.py` is not carried over.
- A draft builds only when `VERCEL_ENV=preview` or `ALLOW_DRAFT_ANSWERS=1`. An unset variable means
  release, so a forgotten setting stops the build instead of publishing a draft.
- The existing wiki job in `release-gate.yml` sets `ALLOW_DRAFT_ANSWERS=1` so its tests run. A
  separate job, "Answer wording approved", runs the approval check without it.
- Status without a script names the build day ("On 27 December 2026 they are not in force yet"),
  so no scheduled rebuild is needed.
- Vitest here has no browser. Clicks, focus and network calls are checked by a committed
  `agent-browser` script, `tests/browser/plain-answers.sh`, which writes its evidence file.
- One pull request. The live site changes once, when it merges.
- A label such as Rule 7(1)(b) opens the whole numbered sub-section with its phrase marked. The
  build checks the phrase sits in the lettered clause; the reader never sees half a list.
- A paragraph with no citation must say why in the record (`uncited`), or the build stops.
- `src/lib/answers.js` is pure: the page passes it the law lookup. A status template that no longer
  fits the law record (the two Rules start on different days) stops the build.
- "Section 6" and "rule 7" typed in search go to that provision, ahead of any word match.
- Text and buttons in saffron are darker everywhere on the public site, to reach 4.5 to 1.
- Tests are named after their criterion (`ac5: …`).

## Tasks

### T1: Write the breach answer record with its passages
- status: done
- implements: AC5
- depends_on: none
- files: src/data/answers/personal-data-breach.json, src/lib/answer-passages.js, scripts/build-answer-passages.mjs, scripts/check-citations.mjs, tests/answer-passages.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && node scripts/build-answer-passages.mjs --check && node scripts/check-citations.mjs && npx vitest run tests/answer-passages.test.js
- notes: hard part is clauses: 27(1)(b), 7(1)(a) to (e), and 7(2)(b), which holds (i) to (vi).

### T2: Compare start dates on the Indian calendar
- status: done
- implements: AC7
- depends_on: none
- files: src/lib/dates.js, src/lib/useToday.js, tests/dates.test.js
- risk: tier1
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/dates.test.js
- notes: today `isInForce` turns true at 05:30 in India on the start date. This also corrects
  the badges on every Rule page. "Today" is never earlier than the build day.

### T3: Work out the status lines
- status: done
- implements: AC7
- depends_on: T1, T2
- files: src/lib/answers.js, src/lib/when.js, src/components/law/WhenBand.jsx, tests/answers.test.js, tests/home.test.js
- risk: tier1
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/answers.test.js tests/home.test.js
- notes: templates are S1 to S10 in evals.md, word for word.

### T4: Stop unapproved wording at the build
- status: done
- implements: AC6
- depends_on: T3
- files: scripts/check-answer-approval.mjs, package.json, .github/workflows/release-gate.yml, tests/approval.test.js
- risk: tier1
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/approval.test.js
- notes: CI change: read-only token, no secrets. Test the unset, `preview` and `production`
  values. `--fingerprint <slug>` prints the value; it goes in only on Dilip's approval.

### T5: Build the answer page
- status: done
- implements: AC3
- depends_on: T3
- files: src/components/screens/Question.jsx, src/styles/question.css, src/App.jsx, src/lib/seo.js, tests/question.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run tests/question.test.js
- notes: labels are links to the full passage below, so they work without a script.

### T6: Mark drafts on the page
- status: done
- implements: AC6
- depends_on: T4, T5
- files: scripts/prerender.mjs, src/components/screens/Question.jsx, src/lib/seo.js, tests/question.test.js
- risk: tier1
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run tests/question.test.js
- notes: `index.html` carries its own robots tag, which the prerender must replace, not repeat.

### T7: Show the cited words beside or under the sentence
- status: done
- implements: AC4
- depends_on: T5
- files: src/components/law/LawPanel.jsx, src/components/screens/Question.jsx, src/styles/question.css, tests/question.test.js, tests/browser/plain-answers.sh
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run tests/question.test.js && bash tests/browser/plain-answers.sh e4

### T8: Give the sign-up form its own file
- status: done
- implements: AC2
- depends_on: none
- files: src/components/home/SubscribeForm.jsx, src/components/screens/Home.jsx, src/data/privacyNotice.js, tests/privacy.test.js, tests/baselines/front-page.json
- risk: tier1
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/privacy.test.js
- notes: tier1: personal data. What it saves does not change. Only a code comment changes in
  the notice file. The baseline is today's front-page text, saved from a build of main first.

### T9: Build the organisations page
- status: done
- implements: AC2, AC11
- depends_on: T8
- files: src/components/screens/ForOrganisations.jsx, src/App.jsx, src/lib/seo.js, tests/organisations.test.js, tests/privacy.test.js
- risk: tier1
- size: M
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/organisations.test.js tests/privacy.test.js
- notes: the common questions' structured data moves here in T11, so it is never on two pages.
  The form saves `/for-organisations` as its page, which the notice already covers.

### T10: Add the front-page search
- status: done
- implements: AC8, AC9
- depends_on: T1
- files: src/lib/search.js, src/components/home/Search.jsx, src/data/search-words.json, tests/search.test.js, tests/browser/plain-answers.sh
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/search.test.js
- notes: the input has no `name` and has `autocomplete="off"`. Typed text is escaped before it
  is used in a pattern. The list is its own chunk, loaded on first use.

### T11: Rebuild the front page
- status: done
- implements: AC1, AC11
- depends_on: T5, T9, T10
- files: src/components/screens/Home.jsx, src/data/homeContent.js, src/styles/home.css, src/lib/seo.js, tests/home.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run tests/home.test.js
- notes: `tests/situations.test.js` reads the front page today; point it at the new page in T12.

### T12: Forward the old front-page links
- status: done
- implements: AC2
- depends_on: T11
- files: src/lib/old-links.js, src/components/screens/Home.jsx, src/components/screens/ForOrganisations.jsx, tests/organisations.test.js, tests/situations.test.js
- risk: tier2
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run tests/organisations.test.js tests/situations.test.js && bash tests/browser/plain-answers.sh e2
- notes: an allow-list of three forms. `#sit-` already scrolls itself; the other two do not.

### T13: Update the menu
- status: done
- implements: AC10, AC11
- depends_on: T12
- files: src/components/marketing/PublicShell.jsx, tests/navigation.test.js, tests/smoke.test.js, tests/baselines/sitemap.txt, tests/bundle-budget.test.js
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && ALLOW_DRAFT_ANSWERS=1 npm run build && npx vitest run
- notes: the sitemap baseline is taken from a build of main.

### T14: Run the release checks on the preview
- status: in-progress
- implements: AC12
- depends_on: T6, T7, T13
- files: specs/plain-answers/evals.md, .sd/qa/plain-answers.md
- risk: tier2
- size: S
- complexity: 3
- verify: bash ~/.claude/skills/sd-design/scripts/gate.sh <preview address>/questions/personal-data-breach --mode read --agent claude-code
- notes: also the other two pages, all browser checks, a screen reader pass, and a first-time
  reader review by an agent that has not read the code.

### T15: Add the deletion answer
- status: done
- implements: AC13
- depends_on: T13
- files: src/data/answers/delete-my-data.json, src/data/answers/index.js, src/lib/answers.js, src/components/law/LawPanel.jsx, tests/deletion.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run && bash tests/browser/plain-answers.sh
- notes: the hard part is the date note. STATUS is in every answer's fingerprint, so a Schedule is
  counted under its Rule and no template changes. Small edits also in search.js, search-words.json,
  questions.js, homeContent.js, Question.jsx and answer-passages.js.

### T16: Add the consent answer
- status: done
- implements: AC14
- depends_on: T15
- files: src/data/answers/take-back-consent.json, scripts/vite-content.mjs, src/components/screens/Home.jsx, src/lib/search.js, tests/consent.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run && bash tests/browser/plain-answers.sh
- notes: the front page and search read virtual:answers, a list made from the approved records at
  build time. Small edits also in LawPanel.jsx, Marked.jsx, links.js, search-words.json and
  homeContent.js.

### T17: Add the answer on seeing your data
- status: in-progress
- implements: AC15
- depends_on: T16
- files: src/data/answers/see-my-data.json, src/data/search-words.json, src/lib/search.js, src/data/homeContent.js, tests/see.test.js
- risk: tier1
- size: M
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run && bash tests/browser/plain-answers.sh
- notes: also corrects one sentence (L1) in delete-my-data.json and take-back-consent.json, each
  with a new fingerprint from Dilip's approval of 28 December 2026.
