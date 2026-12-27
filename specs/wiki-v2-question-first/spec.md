# Spec: dpdpa.wiki v2, question first

**Status:** accepted (Dilip, "Approve both", 2026-12-22)
**Replaced in part:** once `specs/plain-answers` ships, AC1, AC2 and AC4 describe `/for-organisations`, AC11 loses its count of days, and AC12 covers both pages.
**Intent:** ./intent.md
**Date:** 2026-12-22

Evals: `evals.md` (E1–E15, one per acceptance criterion).

## Behavior

The home page opens on "Tell us what happened." A visitor picks one of a short list of
situations (a data breach, a withdrawn consent, keeping data, a sign-up form, children as
users) and the page shows the lines of the Act and the Rules that answer it, word for word,
each with its section or rule, its start date and a link to its page. Without JavaScript
every situation and its lines are on the page as plain sections.

A provision page shows the gazette text by subsection as it does today, and adds three
panels: the definitions of the defined terms it uses, the provisions most often cited with
it in the checked answers, and the checked questions it answers. When the provision has no
plain-language note, the page shows nothing in its place.

/act becomes a map of the nine chapters and 44 sections. Picking a section shows its title,
how many checked answers rely on it and what it is read with; every section is a plain link
as well.

A band on the home page and the map shows the Rules' three start dates and the Rules on each,
with the number of days to the next one.

## UX flow

Current, visitor with a situation:

```
lands on home → reads course pitch and reference cards
  → guesses a section → opens it → reads the whole text
  → sees "Plain-language note pending" and a question list that may not fit
```

Desired, visitor with a situation:

```
lands on home → "Tell us what happened"
  → picks a situation → sees the answering lines, each with provision and start date
    → opens a provision from a line
      → reads the subsection; opens a defined word in "Words this provision uses" → its definition
      → sees "Read it with" → opens a related Rule
      → sees the checked questions this provision answers
  → or opens "The Act, as a map" → picks a section → opens it
```

Desired, visitor without JavaScript: every situation is a heading with its lines below it;
every map section is a link; every definition is listed under its term.

## Contracts

Two committed data files, built from the law file, the glossary and the checked answers.
The site reads them at build time only.

`src/data/law/situations.json`

```json
{
  "version": 1,
  "situations": [
    {
      "id": "breach",
      "label": "We had a data breach",
      "question": "Are affected data principals notified of a personal data breach under the DPDP Act?",
      "answer_urn": "urn:ki:in:dpdp:qa:…",
      "lines": [{ "provision": "S8", "quote": "In the event of a personal data breach, the Data Fiduciary shall give the Board and each affected Data Principal, intimation of such breach in such form and manner as may be prescribed." }]
    }
  ]
}
```

- `id`: kebab-case, unique. `label`: our words, at most 40 characters.
- `question`: the checked answer's title, unchanged. `answer_urn`: that answer's URN.
- `lines[].provision`: a label in the law file. `lines[].quote`: exact text from that
  provision (whitespace may differ). A quote that starts mid-sentence is shown with a
  leading "…".

`src/data/law/reader-index.json`

```json
{
  "version": 1,
  "built_from": { "answers": 511, "answers_sha256": "…" },
  "provisions": {
    "S8": {
      "answer_count": 106,
      "questions": ["Are affected data principals notified …?"],
      "read_with": [{ "provision": "R7", "count": 17 }]
    }
  }
}
```

- `questions`: titles of checked answers whose cited list includes the provision, at most
  5, in a fixed order: answers citing the fewest provisions first, then by title.
- `read_with`: other provisions cited in the same answers at least twice, at most 3,
  highest count first.

## System context

- **Law file** (`provisions.json`, committed): gazette text, start dates, source hashes.
  Read-only here.
- **Glossary** (`glossary.json`, committed): the 32 definitions, each verbatim from
  Section 2.
- **Checked answers** (`evals/corpus/answer_kos.jsonl.gz`, committed at the repo root,
  outside the wiki's build root): read by a local script that writes `reader-index.json`.
  Nothing from them reaches the site except question titles, counts and provision labels.
- **Situations** (`situations.json`, committed): hand-picked, each line checked against the
  law file at build time.
- **Site build** (Vite, prerender): turns all of it into static HTML. Nothing is fetched at
  run time; no data leaves the visitor's browser.

Trust boundary: the checked answers carry model-written summaries. They stay out of the
site. Only their titles and their verbatim evidence cross into it.

## Alternatives considered

- **Show the checked answers' summaries under each situation.** Rejected: they are
  model-written prose, unreviewed for the public; G2 says only gazette words are shown as law.
- **Free-text search over the checked answers on the home page.** Rejected for this cycle:
  a typed question that matches nothing needs a fallback we have not designed, and a
  near-miss match would show the wrong law. The situation list is curated and checkable.
- **Read the answers file from the wiki build on Vercel.** Rejected: it sits outside the
  wiki's build root. A committed derived file is how the law file already works.
- **Show the mis-tagged reader questions with a warning.** Rejected: a known-wrong list
  does not belong on a site whose promise is accuracy.
- **Keep "Plain-language note pending".** Rejected: it shows 75 times that the site is
  unfinished, and tells the reader nothing.

## Risks & mitigations

| # | Risk | Type | Mitigation | Status | Tested by |
|---|---|---|---|---|---|
| R1 | A quote is not verbatim | legal | build fails on any quote not found in its provision | open | E3 |
| R2 | "Read it with" pairs look wrong | trust | Dilip's 30-pair review (A2); panel can ship off | open | E7, A2 |
| R3 | A start date is wrong | legal | dates checked against Rule 1 (A3) | open | E11, A3 |
| R4 | Situation labels read as advice | legal | labels describe events, not duties; legal gate on the list | open | E5 |
| R5 | Home gets heavier and slower | performance | situations data under 20 KB; no new runtime fetch | open | E15 |
| R6 | Map is unusable on a phone | usability | 44 px targets, wraps at 375 px | open | E14 |

## Boundaries

- Always: show law only as verbatim gazette text with its provision and start date; keep
  every page readable without JavaScript; run the citation gate and the full test suite.
- Ask first: adding, removing or relabelling a situation; any wording that states what the
  law requires; turning on analytics; showing anything from the checked answers beyond
  titles and counts.
- Never: show a model-written summary as law; lead with a penalty amount; invent a count;
  set a cookie; ship a "soon" label for a feature with no plan.

## Acceptance criteria

### AC1: Situations are on the page without JavaScript
- traces: G1
- given: a production build
- when: the home page HTML is read with scripts off
- then: every situation in `situations.json` appears as a heading followed by its lines,
  each with its provision label, start date text and a link to the provision page

### AC2: Picking a situation shows its lines
- traces: G1
- given: the home page with scripts on
- when: a visitor clicks, taps or presses Enter on a situation
- then: that situation's lines replace the shown ones, its control reads
  `aria-pressed="true"` and the others `"false"`, and focus stays on the control

### AC3: A quote that is not verbatim stops the build
- traces: G2, G6
- given: `situations.json` with a line whose quote is not in its provision's text, or
  whose provision label is not in the law file
- when: the build runs
- then: it fails and names the situation id and the provision

### AC4: Every line carries its provision and start date
- traces: G2, G5
- given: any shown line
- when: it renders
- then: it shows the provision's display label linked to its page and the same start-date
  text the provision page shows for that provision on that day; an Act section, whose
  start date is not yet verified, shows no date on either (as today)

### AC5: The situation list passes the legal gate
- traces: G2, G6
- given: the five situation labels
- when: reviewed under saralprivacy-legal-gate
- then: no label states a duty, a penalty or a date; the gate's ledger is filed in
  `evals.md`

### AC6: Defined terms are explained on the provision page
- traces: G3
- given: a provision whose text uses one or more glossary terms: whole words, case as in the
  glossary, the longest term winning where terms overlap ("personal data breach" is not
  also "personal data" or "data" at the same place), the provision's own definitions left
  out, and Rule 2's terms counted only on Rules and Rules' Schedules
- when: its page renders
- then: a panel lists those terms in order of first use, each as a native disclosure with
  its clause and definition verbatim and a link to its glossary page; a provision that
  uses none shows no panel

### AC7: "Read it with" uses only checked answers
- traces: G3
- given: `reader-index.json`
- when: a provision page renders
- then: it lists up to three provisions cited with it in at least two checked answers,
  each linked, with the count and the words "cited together in checked answers"; a
  provision with none shows no panel

### AC8: Questions come from checked answers, not the old tags
- traces: G3, G6
- given: `reader-index.json`
- when: a provision page renders
- then: it shows the number of checked answers citing it and up to five of their
  questions; the old `questions` list from the law file is not shown anywhere, course
  module pages included, which take their top question per provision from the same index;
  a provision with no checked answers shows no question panel

### AC9: No "pending" placeholder
- traces: G6
- given: a provision with no plain-language note
- when: its page renders
- then: neither the note heading nor any placeholder text appears

### AC10: The Act as a map
- traces: G4
- given: /act
- when: it renders, with or without scripts
- then: it shows the nine chapters with their numerals and titles and all 44 sections as
  links; with scripts on, picking a section shows its title, answer count and "Read it
  with" list without leaving the page

### AC11: What applies when
- traces: G5
- given: the law file's Rule start dates
- when: the home page or /act renders
- then: a band lists each distinct Rule start date, the Rules and Schedules starting on it,
  "in force" for dates on or before today, and the whole number of days to go for later
  dates (at least 1, counted on the Indian calendar); the Act's sections are not given a
  date. "Today" is the build day in the prerendered HTML and the reader's day once the
  page has hydrated, as for every commencement badge on the site

### AC12: Unsupported claims are gone from the home page
- traces: G6
- given: the home page
- when: it renders
- then: no penalty amount appears in a card title or label, and the words "Bi-temporal"
  and "see what applied when" do not appear

### AC13: Nothing else regresses
- traces: G2, G4
- given: the existing test suite and sitemap
- when: the build and tests run
- then: all tests pass, the sitemap lists at least the 129 URLs it lists today, and every
  page keeps one h1 and a unique title

### AC14: Works on a phone and by keyboard
- traces: G1, G4
- given: home, one provision page and /act at 375 px
- when: opened and used by keyboard and touch
- then: no page scrolls sideways, every control is at least 44 px and reachable by Tab
  with a visible focus ring, and text contrast is at least 4.5:1

### AC15: Stays fast
- traces: G1
- given: a production build
- when: the bundle-budget test and the design gate run on home and /act
- then: `situations.json` is under 20 KB, the home JavaScript stays within the existing
  budget, and LCP ≤ 2.5 s and CLS ≤ 0.05 in the gate

## Non-functional

- No runtime network requests beyond what the site makes today.
- No new cookies or storage.
- Build time grows by under 10 seconds.

## Out of scope

Model-written answers (NG1), writing the notes (NG2), Hindi (NG3), analytics (NG4), answer
pages (NG5), the workspace, and any change to the law file's text.

## Open questions

- Q1: resolved 2026-12-22, Dilip approved the five situations as listed.
  Blocks AC1, AC5.
- Q2 (Dilip, before release): the 30-pair "Read it with" review (A2). Blocks AC7 shipping.
  A3 rides with it: Dilip checks the three Rule start dates against Rule 1's text.
- Q3 (Dilip, before release): Search Console access (A5). Blocks only the lagging measure.
- Q4 (Dilip, after the preview): do the new question lists fit their provisions? The EGM
  review found one weak fit already (Section 2 lists "Are appellate tribunals specific to
  India?"). If many miss, the question panel moves behind a per-provision allow-list.
- Q5 (build, T8): the picker hides four of five situations after hydration; T8 measures
  CLS on the home page and moves the hide before first paint if it exceeds 0.05.

## Review response (EGM, 2026-12-22)

Reports: `egm-review/spec-review.md`, `egm-review/plan-review.md`. Both Blockers are fixed in
code and in AC6 and AC8 above (overlapping terms; module pages showing the old tags). The
Majors are answered in AC4 (Act sections show no date), AC11 (what "today" is), the
Contracts (question order, a verbatim example), Q4 (question fit) and Q5 (CLS). Read it
with stays on until Dilip's 30-pair check (Q2); if it fails, T1's `MIN_TOGETHER` rises or
the panel is removed in one commit.

## Review response (code review round 1, 2026-12-22)

Report: `.sd/review-wiki-v2-faee6cf.md` (Fix first), `.sd/security-wiki-v2-faee6cf.md` (Pass).

- AC3 tightened. A situation line is a whole sentence of its provision, ending at its
  full stop, or it ends with "…" where the gazette goes on. It starts and ends on whole
  words. The build gate enforces this. Two lines had been cut mid-provision (Section 8's
  retention line stopped before limb (b); Rule 8(3) stopped before "after which … erased"):
  both now run to the end of the sentence, and the retention line is Section 8(7), the
  erasure duty.
- AC7 and AC8 amended. The 511 answers are model-drafted and pending legal review, so
  the site no longer calls them "checked". Read it with says "draft answers, not yet
  legally reviewed". Answer titles show only once listed in
  `src/data/law/reviewed-questions.json`, which starts empty: until Dilip's legal gate
  clears titles, provision and module pages show no question panel.
- Each situation's question is its answer's own title and the answer exists (test).
- The Rule 23 fabrication check is back to a 200-character window; Rule 15's real title
  is blanked only where it follows its own label.

### Legal gate on the home page (11 lines, 5 questions)

| Situation | Line | Verdict |
|---|---|---|
| breach | S8(6) whole; R7 opening, marked "…", applies from 13 May 2027 | pass |
| withdraw | S12(3) whole sentence; S6(5) second clause, leading "…" | pass |
| retain | S8(7) whole; R8(3) to sentence end, applies from 13 May 2027 | pass |
| notice | S5(1) whole; R3 (a) and (c)(i) items, marked "…" | pass |
| children | S9(3) whole; Fourth Schedule Part A heading added before the educational-institution item, so the item reads as an exemption | hedge, fixed |

The five questions are neutral questions, not claims. "Privacy notice or policy" uses a
word the Act does not; the lines answer it with the notice duty. Pass.

## Review response (code review round 2, 2026-12-22): whole sub-sections

Round 2 (`.sd/review-wiki-v2-d9df9af.md`, Fix first) found the quote gate could still pass
a cut that changes the law (F10), the Section 12(3) line dropped its trigger (F11), and the
five home-page questions were unreviewed answer titles (F12). Quote cuts survived two
fixes, so Dilip approved a different approach ("Yes, rework", 2026-12-22):

- AC3 replaced. A situation line names a provision and one numbered sub-section
  (`{ "provision": "S8", "unit": "7" }`). The page shows that sub-section whole, from its
  "(n)" to the next, Illustrations and Explanations left out. No line carries its own
  quote. Sections and Rules only; Schedule rows are not sub-sections.
- `src/lib/units.js` splits the law text; a test checks every Section and Rule numbers
  1..n. `scripts/build-situation-lines.mjs` writes the ten sub-sections the browser
  needs to `situation-lines.json`; the build gate fails if that file differs from the law
  file.
- Lines now: breach S8(6), R7(1); withdraw S6(6), S8(7); retain S8(7), R8(3); notice
  S5(1), S6(1); children S9(1), S9(3), S9(4). The Fourth Schedule row and Section 12(3)
  are gone.
- The five questions are SaralPrivacy's own wording, not answer titles, and wait for
  Dilip's approval (`questions_approved: false`; Q6 below). AC2's answer_urn is dropped.
- F7: a link to `/#sit-<id>` opens on that situation. F14: module pages with no
  questions use one column. F13's tests covered the old quote gate, which is gone.
- F8 answered, not changed: between 00:00 and 05:30 IST on a start date the band reads
  "1 day to go" while the provision badge, which uses the UTC date like every badge on the
  site, still reads "applies from". Moving all badges to the Indian calendar is a separate
  change.
- Q6 (Dilip, before release): approve the five questions as worded in situations.json.

## Review response (code review round 3, 2026-12-22)

Round 3 (`.sd/review-wiki-v2-c639b1c.md`, Fix first) confirmed the rework closed F10–F14.
- F16: the questions now stay off the page while `questions_approved` is false, and a test
  reads the built home page to check it.
- F17: the breach situation adds Rule 7(2), the report to the Board.
- F19: picking a situation updates the address, so the link can be shared.
- F18 (withdraw shows S8(7) without R8(3)) and the S9(4) link to Rule 12 are left as
  editorial calls for Dilip.

## Preview pass (first-time user, 2026-12-22)

A first-time-user pass on the PR #29 preview (no code read) completed all four tasks. Fixed:
- On a phone, a tapped situation scrolled nowhere: the answer now scrolls into view.
- The home page and the Act card said every line carries its start date, but the Act's
  sections carry none yet. The copy now says Rules carry dates and the Act's dates are
  still being checked.
- "Draft answers, not yet legally reviewed" and the citation counts confused the visitor and
  made the law text look unreviewed. Read it with now reads "Provisions most often cited
  together with this one in SaralPrivacy's answers", with no counts; the map panel drops
  its count line. Q2 (Dilip's 30-pair check) still gates it.
- The children situation adds Section 9(2). Under the situations: "These are the main
  lines, not the whole law: open each provision for the rest."
- The /act lede no longer says "45 provisions" after "Forty-four sections".
Left for follow-ups (already on main): links that open a provision at a sub-section, course
labels such as "Peoples Rights", the gazette's stray spaces ("( 1)"), Illustrations run into
clause text, the SHA line on provision pages, map tiles that show numbers only.

- Q6: resolved 2026-12-22, Dilip approved the five questions as worded ("Approve them").
- Q2: resolved 2026-12-22, Dilip checked the 30 strongest Read it with pairs (`.sd/q2-readwith-pairs.md`) and kept all ("All pairs are fine").
- A3: resolved 2026-12-22, Dilip checked the three Rule start dates against Rule 1 ("Dates match").
