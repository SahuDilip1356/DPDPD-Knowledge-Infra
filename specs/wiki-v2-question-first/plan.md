# Plan: dpdpa.wiki v2, question first

**Spec:** ./spec.md
**Date:** 2026-12-22

## Architecture

Static, as today. Two new committed data files feed the prerender:

- `scripts/build-reader-index.mjs` (run by hand, like `sync-law.mjs`) reads
  `../../evals/corpus/answer_kos.jsonl.gz` and writes `src/data/law/reader-index.json`.
- `src/data/law/situations.json` is edited by hand; `scripts/check-citations.mjs` gains a
  verbatim check for it, so `npm run build` fails on a bad quote.

Code anchors on the desired UX tree:

- "picks a situation" → `src/components/home/SituationPicker.jsx`, used by `Home.jsx`
- "sees the answering lines" → `LawLine` in the same folder, reusing `commencement()` and
  `displayLabel()` from `src/lib/law.js`
- "taps a defined word" → `src/components/law/TermsPanel.jsx` in `Provision.jsx`
- "Read it with", "checked questions" → `src/components/law/ReaderPanels.jsx`
- "the Act, as a map" → `ProvisionIndex.jsx` for /act, with `src/components/law/ActMap.jsx`
- "what applies when" → `src/components/law/WhenBand.jsx`, used on home and /act

## Decisions

- Situations are curated, not searched (spec, Alternatives).
- The answers file stays outside the wiki's build root; the derived index is committed.
- No runtime state beyond the selected situation and selected section, held in React state.

## Tasks

### T1: Build the reader index from the checked answers
- status: done
- implements: AC7, AC8
- depends_on: none
- files: deployments/dpdpa-wiki/scripts/build-reader-index.mjs, deployments/dpdpa-wiki/src/data/law/reader-index.json, deployments/dpdpa-wiki/tests/reader-index.test.js
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && node scripts/build-reader-index.mjs --check && npx vitest run tests/reader-index.test.js
- notes: `--check` rebuilds in memory and fails if the committed file differs. Counts
  come from each answer's `body.cited` list.

### T2: Add the situations file with its verbatim gate
- status: done
- implements: AC3, AC5
- depends_on: none
- files: deployments/dpdpa-wiki/src/data/law/situations.json, deployments/dpdpa-wiki/scripts/check-citations.mjs, deployments/dpdpa-wiki/tests/situations.test.js, specs/wiki-v2-question-first/evals.md
- risk: tier1
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && node scripts/check-citations.mjs && npx vitest run tests/situations.test.js
- notes: blocked on Q1. The test plants a non-verbatim quote and an unknown provision in a
  temp copy and expects the gate to fail naming both. Legal-gate ledger for the labels goes
  in evals.md.

### T3: Build the situation picker on the home page
- status: done
- implements: AC1, AC2, AC4
- depends_on: T2
- files: deployments/dpdpa-wiki/src/components/home/SituationPicker.jsx, deployments/dpdpa-wiki/src/components/screens/Home.jsx, deployments/dpdpa-wiki/src/styles/home.css, deployments/dpdpa-wiki/tests/home.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/home.test.js
- notes: prerender every situation as its own section; the script hides all but the chosen
  one only after hydration, so the no-script HTML holds them all (AC1).

### T4: Add the start-date band to the home page
- status: done
- implements: AC11
- depends_on: none
- files: deployments/dpdpa-wiki/src/components/law/WhenBand.jsx, deployments/dpdpa-wiki/src/lib/when.js, deployments/dpdpa-wiki/src/components/screens/Home.jsx, deployments/dpdpa-wiki/tests/home.test.js
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/home.test.js
- notes: dates come from `in_force_from` only. Days to go are computed at build and again
  on the client with `useToday`, so a stale build still shows the right count.

### T5: Show defined terms on provision pages
- status: done
- implements: AC6
- depends_on: none
- files: deployments/dpdpa-wiki/src/components/law/TermsPanel.jsx, deployments/dpdpa-wiki/src/components/screens/Provision.jsx, deployments/dpdpa-wiki/src/styles/law.css, deployments/dpdpa-wiki/tests/provision-pages.test.js
- risk: tier2
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/provision-pages.test.js
- notes: whole-word match, case as in the glossary ("Board" must not match "board" in
  "onboard"). Without scripts every definition is listed; with scripts a term chip shows one.

### T6: Swap the provision page's reader panels
- status: done
- implements: AC7, AC8, AC9
- depends_on: T1
- files: deployments/dpdpa-wiki/src/components/law/ReaderPanels.jsx, deployments/dpdpa-wiki/src/lib/reader.js, deployments/dpdpa-wiki/src/components/screens/Provision.jsx, deployments/dpdpa-wiki/src/lib/module-build.js, deployments/dpdpa-wiki/scripts/vite-content.mjs
- risk: tier2
- size: S
- complexity: 3
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/provision-pages.test.js
- notes: grep the built HTML for "pending" and for one known old tag (S7's breach
  question) in the test.

### T7: Turn /act into the map of the Act
- status: todo
- implements: AC10, AC11
- depends_on: T1, T4
- files: deployments/dpdpa-wiki/src/components/law/ActMap.jsx, deployments/dpdpa-wiki/src/components/screens/ProvisionIndex.jsx, deployments/dpdpa-wiki/src/styles/law.css, deployments/dpdpa-wiki/tests/provision-seo.test.js
- risk: tier2
- size: M
- complexity: 5
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run tests/provision-seo.test.js tests/navigation.test.js
- notes: /rules keeps its list; only /act changes. Chapters come from `CHAPTERS` in law.js.
  The map page also renders `WhenBand` from T4.

### T9: Remove the unsupported claims from the home page
- status: done
- implements: AC12
- depends_on: none
- files: deployments/dpdpa-wiki/src/components/screens/Home.jsx, deployments/dpdpa-wiki/src/data/homeContent.js, deployments/dpdpa-wiki/tests/home.test.js
- risk: tier2
- size: S
- complexity: 2
- verify: cd deployments/dpdpa-wiki && npx vitest run tests/home.test.js
- notes: the "Breach response · up to ₹200 crore" card and the "Bi-temporal" trust row.

### T8: Run the release checks on the whole site
- status: todo
- implements: AC13, AC14, AC15
- depends_on: T3, T4, T5, T6, T7, T9
- files: deployments/dpdpa-wiki/tests/bundle-budget.test.js, deployments/dpdpa-wiki/tests/smoke.test.js
- risk: tier2
- size: S
- complexity: 4
- verify: cd deployments/dpdpa-wiki && npm run build && npx vitest run && bash ~/.claude/skills/sd-design/scripts/gate.sh http://127.0.0.1:4173/ --mode read --src src --agent claude-code
- notes: gate runs against `vite preview`; record 375 px, keyboard and contrast results in
  `.sd/qa/`.
