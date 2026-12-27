# Plan: plain answers for the public

**Status:** draft
**Spec:** ./spec.md
**Date:** 2026-12-27

## Architecture

Static pages, as today. All paths below are under `deployments/dpdpa-wiki`.

- Answer records live in `src/data/answers/*.json`. `scripts/check-citations.mjs`, which already
  runs first in `npm run build`, checks them.
- `src/lib/answers.js` is the one place that turns a citation into its passage and its date
  line. It reuses `unitsOf` (`src/lib/units.js`) for numbered sub-sections and
  `src/data/law/glossary.json` for the Section 2 definitions, and drops a trailing
  `CHAPTER …` heading (Sections 28 and 34 have one).
- Dates use `commencement()` and `isInForce()` (`src/lib/law.js`) with `useToday()`, so the
  prerendered page and the hydrated page agree.

Code anchors on the desired flow:

- "sees a search box and six questions" → `src/components/screens/Home.jsx`, `src/components/home/Search.jsx`
- "reads the answer" → `src/components/screens/Question.jsx`
- "chooses a label" → `src/components/law/LawPanel.jsx`
- "For organisations" → `src/components/screens/ForOrganisations.jsx`, with today's `SituationPicker.jsx`

What exists and is reused: `PublicShell`, `WhenBand`, `SituationPicker`, `SubscribeForm` (inside
`Home.jsx` today), `headFor` and the prerender. `SearchOverlay.jsx` is the workspace's search over
live data; it is not reused.

## Decisions

- The mockup's page text is the starting wording. Its `build.py` is not carried over.
- Approval is a fingerprint in the record: SHA-256 over the reader-visible text and citations.
  `scripts/check-citations.mjs --fingerprint <slug>` prints it; only Dilip's approval puts it in.
- A release build is one with `VERCEL_ENV=production`; any other build is a preview (AC6).
- Tests are named after their criterion (`ac5: …`).

## Tasks

### T1: Write the breach answer record with its build check
- status: todo
- implements: AC5, AC6
- depends_on: none
- files: src/data/answers/personal-data-breach.json, src/lib/answers.js, scripts/check-citations.mjs, tests/answers.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && node scripts/check-citations.mjs && npx vitest run tests/answers.test.js
- notes: hard part is `unitsOf` on the real text: Section 34 has no "(1)", and Section 28(12)
  and 34 end in a chapter heading. The record starts unapproved.

### T2: Work out status lines from the law record
- status: todo
- implements: AC7
- depends_on: T1
- files: src/lib/answers.js, src/components/law/WhenBand.jsx, tests/answers.test.js, tests/home.test.js
- risk: tier1
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/answers.test.js tests/home.test.js
- notes: tests pass a fixed day and a law record with made-up dates. Removes "days to go" from
  the band, which replaces check E11 of the v2 spec; say so in that file.

### T3: Build the answer page
- status: todo
- implements: AC3
- depends_on: T2
- files: src/components/screens/Question.jsx, src/styles/question.css, src/App.jsx, src/lib/seo.js, tests/question.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/question.test.js
- notes: labels are links to the full passage below, so they work without a script.

### T4: Show the cited words beside or under the sentence
- status: todo
- implements: AC4
- depends_on: T3
- files: src/components/law/LawPanel.jsx, src/components/screens/Question.jsx, src/styles/question.css, tests/question.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/question.test.js
- notes: focus return and the phone layout also get a browser check (E4).

### T5: Move the business content to its own page
- status: todo
- implements: AC2
- depends_on: none
- files: src/components/screens/ForOrganisations.jsx, src/components/home/SubscribeForm.jsx, src/components/home/SituationPicker.jsx, src/App.jsx, tests/organisations.test.js
- risk: tier1
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/organisations.test.js tests/privacy.test.js tests/situations.test.js
- notes: tier1 because the email form moves. What it saves and its notice
  text stay as they are; the page address it saves becomes `/for-organisations`, which is correct.

### T6: Add the front-page search
- status: todo
- implements: AC8, AC9
- depends_on: T1
- files: src/lib/search.js, src/components/home/Search.jsx, src/data/search-words.json, tests/search.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/search.test.js
- notes: the input has no `name`, so a submit without a script sends nothing. No pattern is
  built from typed text without escaping.

### T7: Rebuild the front page
- status: todo
- implements: AC1
- depends_on: T3, T5, T6
- files: src/components/screens/Home.jsx, src/data/homeContent.js, src/styles/home.css, tests/home.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/home.test.js
- notes: includes the forward from old `/#…` links to `/for-organisations`.

### T8: Update the menu with its page details
- status: todo
- implements: AC10, AC11
- depends_on: T7
- files: src/components/marketing/PublicShell.jsx, src/lib/seo.js, src/entry-server.jsx, tests/navigation.test.js, tests/smoke.test.js
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run
- notes: compare the new sitemap with the one built from main; only additions are allowed.

### T9: Run the release checks on the preview
- status: todo
- implements: AC12
- depends_on: T4, T8
- files: specs/plain-answers/evals.md, .sd/qa/plain-answers.md
- risk: tier2
- size: S
- complexity: 3
- verify: bash ~/.claude/skills/sd-design/scripts/gate.sh <preview address>/questions/personal-data-breach --mode read --agent claude-code
- notes: also the front page and `/for-organisations`, the browser checks in E2, E4 and E12, a
  screen reader pass and a first-time-reader review by an agent that has not read the code.
