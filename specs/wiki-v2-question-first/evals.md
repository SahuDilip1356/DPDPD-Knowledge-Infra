# Evals: dpdpa.wiki v2, question first

Approved by Dilip on 2026-12-22 ("Approve both": these evals and the five situations). Each is pass or fail; one per acceptance criterion.
Commands run from `deployments/dpdpa-wiki`.

| ID | Checks | Pass when | How |
|---|---|---|---|
| E1 | AC1 | Every situation, its lines, provision labels, dates and links are in the no-script home HTML | `npx vitest run tests/home.test.js` reads `dist/index.html` |
| E2 | AC2 | Click, tap and Enter switch the lines; `aria-pressed` follows; focus stays | browser check, keyboard and touch, recorded in `.sd/qa/` |
| E3 | AC3 | A planted non-verbatim quote and an unknown provision each fail the build, naming the situation and provision | `npx vitest run tests/situations.test.js` |
| E4 | AC4 | Each line's start-date text equals the provision page's for the same day | `tests/home.test.js` compares against `commencement()` |
| E5 | AC5 | Legal-gate ledger below: all labels pass | this file |
| E6 | AC6 | S8's panel includes Data Fiduciary, Data Principal, Data Processor, personal data breach, specified purpose, each verbatim; longest term wins; "Board" does not match inside another word; Section 2 shows no panel (its own definitions) | `tests/provision-pages.test.js` |
| E7 | AC7 | S8 lists R7 (17), R13 (14), R6 (11) with "cited together in checked answers"; a provision with no pair cited twice shows no panel | `tests/provision-pages.test.js` |
| E8 | AC8 | S8 shows "106 checked answers"; no page shows any old `questions` entry (S7's breach question checked by name) | `tests/provision-pages.test.js` |
| E9 | AC9 | No built page contains "Plain-language note pending" | `grep -r "note pending" dist` finds nothing |
| E10 | AC10 | /act HTML has 9 chapter headings and 44 section links; picking a section shows its panel | `tests/provision-seo.test.js` plus a browser check |
| E11 | AC11 | Band shows 13 Nov 2025 and 13 Nov 2026 as in force and 13 May 2027 with days to go on 2026-12-22 (142); no Act section gets a date | `tests/home.test.js` with a fixed date |
| E12 | AC12 | Home HTML has no "₹" in card titles and no "Bi-temporal" | `tests/home.test.js` |
| E13 | AC13 | Full suite passes; sitemap ≥ 129 URLs; one h1 and a unique title per page | `npx vitest run` |
| E14 | AC14 | Home, S8 and /act at 375 px: no sideways scroll, controls ≥ 44 px, Tab reaches all, contrast ≥ 4.5:1 | browser check plus the design gate |
| E15 | AC15 | `situations.json` < 20 KB; bundle budget passes; gate LCP ≤ 2.5 s, CLS ≤ 0.05 | `tests/bundle-budget.test.js` and `gate.sh` |

## Legal-gate ledger for the situation labels (E5)

Checked under saralprivacy-legal-gate on 2026-12-22. Each label names an event at the
reader's desk; none states a duty, a penalty, a date or an outcome.

| Label | Claim it makes | Result |
|---|---|---|
| We had a data breach | none (an event) | pass |
| A customer withdrew consent | none (an event) | pass |
| We keep customer data for years | none (an event) | pass |
| We collect data through a form | none (an event) | pass |
| Our users include children | none (an event) | pass |

The lines under each label are gazette text, checked by E3. The questions are the checked
answers' titles; they ask, they do not assert.
