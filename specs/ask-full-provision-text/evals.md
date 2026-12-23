# Checks: Ask shows its model the whole provision and its start date

**Status:** approved (Dilip, "Approve F1 -F10.", 2026-12-23)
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
  provisions. The next section says what each date rests on.
- **Format:** the training format, `In force from <date>: <provision>.`, then the text.
- **`Date:` line:** removed, as approved in platform check E6 (PR #30).

## What each date rests on

| Provisions | Basis |
|---|---|
| Section 1(2) and sections 2 to 44 | G.S.R. 843(E), which names each one |
| Rules 1 to 23 | Rule 1(2) to (4), which names each one |
| The Act's Schedule | Our reading: it sets the penalties the Board imposes under section 33(1), so it takes section 33's date. The line says "applied through section 33" |
| The Rules' seven Schedules | Our reading: each takes the date of the rule it works through, and its line names that rule |
| Section 1(1), the Act's name | No date is shown. G.S.R. 843(E) does not name it. Our law file has 11 August 2023, the day of assent, typed in by the build script |

G.S.R. 843(E) counts from its publication. The issue is dated 13 November 2025 but was
digitally signed on 14 November, so each of its dates could be read as one day later. We use the 13th, as
the public site does for the Rules.

## Gazette notifications (G.S.R. and S.O. numbers)

These cannot be supplied the same way yet. The corpus contract refuses their sources until
official-sources T3, the source list is empty, and our local records are paraphrases, not
gazette text. The 14 training examples that need a notification stay set aside.

## Change needed on PR #30

If Dilip approves, check E6, AC6 and the context block in `specs/dpdpa-wiki-platform/` need
the same change, made by the session that owns that branch. In the prompt, S8 reads
"In force from 13 May 2027: section 8.", and R7 and R1 use the same form. "Start date not yet
verified" goes. The rest of E6 (no `Date:` line, the `/health/ready` rule) stands.

## Checks

| ID | Pass when |
|---|---|
| F1 | For each of the 75 provisions, the prompt holds the whole gazette text, with no cut mark |
| F2 | F1 holds on all four retrieval paths: vector and keyword search, on Supabase and on SQLite |
| F3 | Section 8 shows "In force from 13 May 2027: section 8."; Rule 7 shows "In force from 13 May 2027: rule 7." |
| F4 | Sections 6, 27 and 44 show a separate date for each part; section 1 shows only section 1(2)'s date |
| F5 | The table covers all 75 provisions; its Rule dates equal `provisions.json`; its Act dates match a parse of the G.S.R. 843(E) wording, and its Schedule dates equal those of the section or rule named in the line |
| F6 | No `Date:` line appears in the prompt |
| F7 | Pre-written answers and document records keep their text; `summary`, the ranking order and the API's response do not change |
| F8 | A provision with no stored full text, or not marked verbatim, falls back to its summary and is logged; the prompt tells the model "Only part of this provision's text is shown."; no date is made up |
| F9 | With the same text and dates, the date lines and layout equal those from `knowledge_objects()` on `feat/slm-training`, except the section 1(1) date, which training must drop too |
| F10 | Backend tests, both offline evals and the corpus contract pass before and after; no baseline metric falls |

F1 to F8 are in `deployments/dpdpa-backend/src/tests/test_full_provision_text.py`. F9 compares
against the builder on `feat/slm-training`, by hand: 72 of 75 provisions match byte for byte.
Section 1 differs as approved. For the First and Fourth Schedules the builder prints the date
sentence twice, so F9 is met in full only once the builder prints it once.

## Not covered

- Whether answers improve. That needs a paid `--live` run, which Dilip starts.
- The old wording of sections 9(1) and 10(2)(c)(ii), which S.O. 5458(E) corrected. That is
  official-sources T8.
