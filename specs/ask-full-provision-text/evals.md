# Checks: Ask shows its model the whole provision and its start date

**Status:** draft, waiting for Dilip
**Risk:** high (changes the prompt behind legal answers)
**Date:** 2026-12-23

Today Ask gives its model the first 1,500 characters of a provision. 28 of the 75 provisions
are longer than that, and 38% of the law's characters are never shown. Section 8 stops partway
through sub-section (7). Act sections carry only "Date: 2023-08-11", the date the Act was
published.

## Design

- **Full text:** read from `body.full_text`, which every stored provision already has and the
  corpus contract checks word for word. `summary` stays as it is, because the search index,
  keyword ranking and the API read it. No store write and no re-indexing.
- **Start dates:** one committed table in the backend, with an entry for each of the 75
  provisions. Act dates come from G.S.R. 843(E); Rule dates from rule 1 of the Rules.
- **Format:** the training format, `In force from <date>: <provision>.`, then the text.
- **`Date:` line:** removed, as approved in platform check E6 (PR #30).

## Checks

| ID | Pass when |
|---|---|
| F1 | For each of the 75 provisions, the prompt holds the whole gazette text, with no cut mark |
| F2 | F1 holds on all four retrieval paths: vector and keyword search, on Supabase and on SQLite |
| F3 | Section 8 shows "In force from 13 May 2027: section 8."; Rule 7 shows "In force from 13 May 2027: rule 7." |
| F4 | Sections 1, 6, 27 and 44 show a separate date for each part |
| F5 | The table covers all 75 provisions; its Rule dates equal `provisions.json`; its Act dates match a parse of the G.S.R. 843(E) wording, except section 1(1) and the Schedule, which that notification does not name |
| F6 | No `Date:` line appears in the prompt |
| F7 | Pre-written answers and document records keep their text; `summary`, the ranking order and the API's response do not change |
| F8 | A provision with no stored full text falls back to its summary and is logged; no date is made up |
| F9 | With the same text and dates, the date lines and layout equal those from `knowledge_objects()` on `feat/slm-training` |
| F10 | Backend tests, both offline evals and the corpus contract pass before and after; no baseline metric falls |

F1 to F4 and F6 are in `deployments/dpdpa-backend/src/tests/test_full_provision_text.py`, and
fail today. F5 and F7 to F9 are written with the build.

## Not covered

- Whether answers improve. That needs a paid `--live` run, which Dilip starts.
- The old wording of sections 9(1) and 10(2)(c)(ii), which S.O. 5458(E) corrected. That is
  official-sources T8.
