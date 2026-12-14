# Evals for structured answers (option C)

Status: approved by Dilip on 2026-11-28 ("Start build"). Built on `feat/training-examples`; see Build notes.
Risk tier: High (training data for a model that answers law questions).

## The idea

Today an answer is free text, and the checker has to find every way a number can be
spelled. Three review rounds showed that list never ends.

With option C, each example carries an `answer_template`. The template is plain prose
with typed slots in braces. A figure, a date, an amount or a reference can only enter
through a slot. The checker validates every slot against the law, then renders the
template into `answer`. The prose between slots may not contain a digit, a unit word or a
reference word at all, so there is nothing to spell.

```
"answer_template": "Tell the Board within {period:rules-r7|72 hours} of becoming aware of the breach {ref:rules-r7}."
"answer":          "Tell the Board within 72 hours of becoming aware of the breach (Rule 7)."
```

The closing layer is the unit and reference words. A number means nothing legally
without one ("hours", "crore", "Section"), and units are a short, closed list. Number
spellings are not.

## Slots

| Slot | Renders | Checked against |
|---|---|---|
| `{ref:act-s8}`, `{ref:act-s8#6}`, `{ref:rules-r8,rules-sch3}` | (Section 8), (Section 8(6)), (Rule 8, Third Schedule) | The id exists; the part exists in that provision's text; a claim with a quote cites it |
| `{name:act-s3}` | Section 3 | Same as `ref` |
| `{period:rules-r7\|72 hours}` | 72 hours | The value parses as a number and a unit; that period appears in a quote of a claim citing that id |
| `{amount:act-schedule\|₹250 crore}` | ₹250 crore | The value parses; that amount appears in a quote of a claim citing that id |
| `{count:rules-sch3\|2 crore}` | 2 crore | Same as `amount` |
| `{date:act-s8}`, `{date:act-s6#9}`, `{date:act-s8,rules-r7}` | 13 May 2027 | Nothing typed: the date comes from the in-force table; several ids must share one date |
| `{notification:gsr-846e-2025}` | G.S.R. 846(E) | The id is a known notification |
| `{notified:gsr-846e-2025}` | 13 November 2025 | Nothing typed: the date comes from the notification record |

## Pass/fail checks

Each line below becomes at least one test. "Fail" means the checker reports the example
as failing and names the reason.

**Format**
- E1. An example without `answer_template`, or whose `answer` is not exactly the
  rendered template, fails.
- E2. An unknown slot type, a malformed slot or an unclosed brace fails.

**Prose (the template with every slot removed)**
- E3. Any digit fails, including full-width and other Unicode digits.
- E4. Any character outside letters, spaces and `. , ; : ' " ? ! ( ) -` plus ‘ ’ “ ” — –
  fails. That covers ₹, $, %, §, zero-width characters and Devanagari.
- E5. Any unit or reference word fails, in English or Hinglish:
  - time: minute, hour, hr, day, week, fortnight, month, year, yr, decade, annum, quarter;
    ghanta, ghante, ghanton, din, dino, hafta, hafte, hafton, saptah, mahina, mahine,
    saal, varsh, baras
  - money and counts: rupee, Rs, INR, paisa, paise, crore, cr, lakh, lac, laakh, karod,
    karor, arab, kharab, thousand, hazaar, million, mn, billion, bn, trillion, grand,
    dollar, USD, euro, pound, percent, per cent
  - references: section, sub-section, rule (singular), sub-rule, clause, sub-clause,
    schedule, article, regulation, chapter, paragraph, para, item, entry, and "Part"
    followed by a letter or numeral
  - every plural and case form of the above.
  The peer's round-3 inputs all become tests that must fail: "do hafte", "das hours",
  "chaubis ghanton", "das rupaiye", "pandrah laakh", "fourty-eight hours",
  "sevnty-two hours", "seventytwo hours", "within X days", "Section X", "one lac",
  "one cr", "one bn", "one arab", "one grand", "section one", "sub-rule (ix) of Rule 7",
  "clause (z) of Rule 7".
- E6. A word of five or more letters that is one inserted, deleted or swapped letter away
  from a unit or reference word fails ("hourss", "yeras", "secton"). A short list of real
  words is exempt, such as "cause" next to "clause".
- E7. English and Hinglish number words fail, except "one" (as in "one of the duties").
- E8. A few fixed names pass: "the DPDP Act", "the DPDP Rules", "the Act", "the Rules",
  "the Act and Rules", "the Data Protection Board". Nothing with a number is on that
  list.

**Slots**
- E9. A `ref` or `name` slot fails if the id is unknown, the part is not in that
  provision's text, or no claim with a quote cites that id.
- E10. A `period`, `amount` or `count` slot fails if the value does not parse, or if no
  quote of a claim citing that id contains the same figure ("seventy-two hours" in the
  quote matches 72 hours).
- E11. If a cited provision is not in force on the check date, the template must carry a
  `date` slot for it (or for the part a claim relies on), or the example fails.
- E12. An unknown notification id fails.

**Kept from today's checker, unchanged**
- E13. Quotes are verbatim, at least six words, on word boundaries; labels come from the
  approved sets; refusal lanes use a plain refusal phrase; invented names fail.

**Batches and tests**
- E14. Batches 01 and 02 are converted and report 0 failing. Where a rendered answer
  differs from its legally reviewed v2 text, the difference is listed for a legal
  re-read. Expected differences are small, such as "the same day" becoming a date slot.
- E15. Mutation run: switching off any single check makes at least one test fail. No
  surviving mutants.

## What this does not close

- A misspelled unit word under five letters, such as "dayz", or one with a replaced letter,
  such as "hoyrs" (see Build notes). Fuzzy matching on short
  words would flag ordinary words ("days" is one letter from "dais" and "dads").
- A number with no unit and no slot, such as "within fourty-eight". It has no legal
  meaning on its own, and a legal reviewer still reads every answer.
- Whether the model trains on the template (it would then emit slots and the API would
  render them) or on the rendered text. Both fields are stored. This is decided at step
  3 of the training guide, not here.

## Build notes (2026-11-28)

Choices made while building and in review rounds 1 to 3. Dilip accepted them on 2026-11-28:

- **One date slot can name several provisions** (`{date:act-s8,rules-r7}`) when they start
  on the same date. Most answers say "From 13 May 2027" once for several duties. The slot
  fails if the dates differ.
- **A date slot's provision must be cited by a claim, or brought into force by a quoted part
  of Rule 1** ("Rules 3, 5 to 16, 22 and 23 shall come into force" lets an answer date Rule
  3). Round 1 showed that with no such tie, a refusal answer could give any provision's
  date; round 2 showed that cross-references ("under section 14 of the TRAI Act") must not
  count.
- **Ordinals up to "third" are allowed; "fourth" and later, and month names in any case or
  short form ("november", "Nov"), are not.** "a first description" passes. "the fourteenth
  of May" and "in January" fail, because a date needs no unit word. "May" passes only as the
  verb: at the start of a sentence and not followed by "first", "second" or "third", or as
  lowercase "may" not after a word like "in" or "since".
- **A figure must sit in the same sentence as a ref or name slot naming only its provision**, and
  an `amount` must come from a quote that names rupees, a `count` from one that does not.
  Period values use the house spelling (72 hours, seventy-two hours, one year).
- **A part marker in prose fails** ("(q)", "(zz)", "Act(q)"), as do "cl", "sec", "sch" and
  "Part-A". "(EU)" and "person(s)" pass. Parts are found by the structure of the text, so (i)
  under clause (b) is never taken for clause (i), and a clause cannot skip a numbered
  sub-section ("Rule 7(a)" fails; it is 7(1)(a)).
- **E6 covers inserted, deleted and swapped letters, not replaced ones.** A replaced letter
  turns unit words into common words ("years" into "hears"). "hoyrs" is not caught.

Known gaps, left to the legal read:
- The Schedule is one provision, so a figure is tied to the Schedule but not to its row:
  "{amount:act-schedule|₹200 crore}" for the safeguards breach passes, though that row says
  ₹250 crore. Fixing it needs row-level parts for the Schedule.
- Tense ("already applies now, since 13 May 2027") and vague periods ("overnight", "a score
  of fines").
- The banned words also fail ordinary English: "add a clause to the contract", "as a rule",
  "annual report", "half of the data", "the two of them".

E14: the converter ties each date and figure to the provision its own sentence names. Where
a date such as an opening "From 13 May 2027" covers provisions named only in later
sentences, it is given to them and the example is flagged "check attribution". It also
flags a sentence that names a provision which does not start on the date it gives. 47 of
the 100 carry a flag. Every changed or flagged answer is in
`staging/training-examples/batch01_c_changes.md` and `batch02_c_changes.md`.

## Whole-render check (approved by Dilip on 2026-11-28)

Asked for by Dilip on 2026-11-28 ("Setu: whole-render check") after the PR #17 review at
40313e1. Today the checker reads the prose with each slot blanked to a space, so text glued
to a slot is never seen as part of the figure or reference. These pass today against the
real law, and must fail:

| Template | Renders |
|---|---|
| `under {name:rules-r7}A` | under Rule 7A |
| `under {name:rules-r7}-A` | under Rule 7-A |
| `within l{period:rules-r7\|72 hours}` | within l72 hours |
| `within O{period:rules-r7\|72 hours}` | within O72 hours |
| `{period:rules-r7\|72 hours}{period:rules-r7\|72 hours}` | 72 hours72 hours |

The fix is to render the whole answer, with every slot filled from the law data, and scan
the rendered text instead of the blanked prose.

**Pass/fail checks**
- E16. On the rendered answer, every digit, number word, currency sign, unit word, month
  name, reference ("Section 8", "Rule 7(2)(b)", a schedule name) and notification citation
  must lie wholly inside the rendered span of one slot. Anything found outside a slot fails.
  The five templates above fail.
- E17. A slot's rendered span must have a word boundary on both sides: no letter, digit or
  hyphen may touch it, and two slots may not touch each other. A bracket right after a slot
  still fails (today's rule, kept).
- E18. "May" or "may" followed by a number word or an ordinal ("May one", "may third") is a
  date with no slot, and fails wherever it appears.
- E19. Claim text (`claims[].text`) is checked too. It may state a period, amount or count
  only if its own quote holds the same figure, a date only if it is a start date of its own
  provision, and a reference only to its own provision. "Report within 48 hours under
  Section 9." with a Rule 7 quote fails on both the figure and the reference.
- E20. Training rows carry no unchecked text. The converter no longer writes `answer_v2`
  into a batch. The v2 answers go to a separate `batchNN_v2_answers.jsonl` that the training
  step never reads. A test fails if any batch row has a field outside the checked set (id,
  question, kind, reader, lane, provisions, answer_template, answer, claims and the
  bookkeeping fields source, as_of, drafted_by, review, version).
- E21. Mutation run: switching off the whole-render boundary check, or the claim-text check,
  makes at least one test fail. Both join `mutation_run.py`.
- E22. Batches 01 and 02 are re-run under the new rules. Any example that now fails is
  listed by id and reason before anything is changed, and fixes go through the rewrites file
  and the legal re-read list.

E1 to E15 stay as they are and must stay green.

**Build result (2026-11-28).** The five templates above fail. 79 tests pass and the mutation
run kills 55 of 55. E22: three examples failed on claim text and were fixed through the
rewrites file, each listed in the changes report. In Q-00071 claim 2 named Rule 4 while
citing Rule 1. In Q-00010 claim 3 stated a period only claim 4's quote holds. In Q-00509
claim 2 named the Second Schedule while citing Rule 16. Batches 01 and 02 then report 0
failing.

**Not part of the evals (done in the same change):** rewrite the PR #17 body for the
structured checker; write the converter's outputs through `scripts/safe_output.py`; remove
three unused names. PR #17 will be squash-merged, because nine earlier commits carry a home
path.

## Fail-closed round 3 (approved by Dilip on 2026-11-28)

Asked for by Dilip on 2026-11-28 ("Setu: fail-closed round 3") after the PR #19 review at
afead55. This is the last review round allowed: if round 3 is not Ship, the approach stops
for a rethink. Two leaks remain. Each was reproduced against the real law, along with its
neighbours.

**F6. One mark between two slots passes.** Slots count as touching only when nothing lies
between them, and each letter or digit of a figure only has to sit in *some* slot. All of
these pass today:

| Between `{name:rules-r7}` and `{period:rules-r7\|72 hours}` | Renders |
|---|---|
| `–` `—` `:` `;` `,` `.` `'` `’` `(` `)` `“` `”` `!` `?` | `Rule 7–72 hours`, `Rule 7:72 hours`, `Rule 7,72 hours` ... |
| after `{date:rules-r7}`: `–` `,` `:` | `13 May 2027–72 hours`, `13 May 2027,72 hours` |
| between two `ref` slots: , | (Rule 7),(Rule 7) |

**F7. Claim text is checked against a short list of forms.** Anything not on the list
passes. On a Rule 7 claim, all of these pass today: "48 hrs", "section 9", "rule 9",
"Rules 7 and 9", "Sec. 9", "S. 9", "Schedule III", "13 Nov 2026", "November 13, 2026",
"13th November 2026", "2026-11-13", "13 november 2026", "June 2026", "G.S.R. 999(E)",
"5% of turnover", "clause (b)", and Devanagari digits ("७२ hours").

**Pass/fail checks**
- E23. Two slots are separate only if whitespace lies between them. Punctuation alone does
  not separate them. Every F6 template above fails.
- E24. Each whitespace-separated word of the rendered answer that carries a figure, date,
  unit, month, reference or notification must have all its letters and digits inside one
  slot's span. Inside two slots does not count. `Rule 7–72` and `2027,72` fail, while "(Rule
  7)." and "13 May 2027:" still pass.
- E25. Claim text is checked fail-closed. First the known forms are checked against the
  claim's quote and provision (periods, amounts, counts, dates in the house form,
  references to its own provision). Those that pass are removed. Then the digit (E3), unit
  and reference word (E5) and number word and month (E7) checks run on whatever is left, and
  any notification citation fails. Every F7 example above fails. The batch claim texts
  ("Eighteen months.", "Up to ₹250 crore (The Schedule).", "48 hours' warning.") still pass.
- E26. Mutation run: switching off the whitespace rule (E23), the one-span rule (E24) or the
  leftover-text check (E25) makes at least one test fail.
- E27. Batches 01 and 02 are run again. Any example that now fails is listed by id and
  reason before anything changes, and fixes go through the rewrites file.

E1 to E22 stay as they are and must stay green. Optional, done in the same change: the
real-batch field test (E20) reports a skip when the batch files are missing, rather than
passing silently.

**Build result (2026-11-28).** Every F6 and F7 example above fails. Probing the
neighbours found one more hole, now closed. In Python, `\d` matches Devanagari and other
digits, and `float()` reads them, so "{period:rules-r7|7२ hours}" and "₹२५० crore" passed
as 72 hours and ₹250 crore. Slot values, slot targets and claim text now take ASCII digits
only. 86 checker tests pass, and the mutation run kills 60 of 60. E27: three claim texts
newly failed and were reworded through the rewrites file. Q-00036 had "Under 18.", Q-00047
had "with two exceptions" and N2-008 had "Eighth Schedule languages". Batches 01 and 02 then
report 0 failing.

## Slots in claims (approved by Dilip on 2026-11-28)

Asked for by Dilip on 2026-11-28 ("Slots in claims too") after the PR #19 review at f8491a4
returned Rethink. Since the whole-render check, the rendered answer has held. Every leak
since then has been in `claims[].text`, the one field still checked by lists of patterns.
These pass today on a Rule 7, First Schedule Part A, Third Schedule or Schedule claim:

| Kind | Claim text that passes today |
|---|---|
| a part that does not exist | `Rule 7(9)`, `Rule 7(2)(z)`, `Rule 7(b)`, `From 13 May 2027 (Rule 7(9))` |
| a schedule part that does not exist or is not the claim's own | `First Schedule, Part B` (claim cites Part A), `Third Schedule, Part A`, `Third Schedule, Part B` |
| a figure in a broken form | `7,2 hours`, `7,,2 hours`, `072 hours` and `seventy two hours`, all read as 72 hours |
| an amount in a broken form | `₹2,50 crore`, `₹25,0 crore` and `₹0250 crore`, all read as ₹250 crore |
| an invalid date | `From 31 February 2027.` stops the whole batch run with a crash |

So claim text becomes a template too, checked by the same code as the answer.

**Pass/fail checks**
- E28. Each claim carries a `text_template`: prose with slots, in the same syntax as
  `answer_template`. Its `text` must equal the rendered template exactly. A claim without one
  fails.
- E29. Claim prose passes the same prose checks as the answer (E3 to E7, E18). The rendered
  claim passes the same whole-render checks (E16, E17, E23, E24). A figure, date, unit, month,
  reference or notification outside a slot fails. Every row of the table above fails.
- E30. A slot in a claim may name only that claim's own provision (its `cite`), and the
  claim's own quote must back it. That covers parts, figures and dates. For example,
  `{ref:rules-r7#9}` fails because Rule 7 has no part 9, and `{period:rules-r7|72 hours}`
  passes only if the claim's own quote holds seventy-two hours. A slot naming any other
  provision, including another part of a schedule, fails.
- E31. A claim's date slot renders only its own provision's start date. A notification slot
  in a claim fails.
- E32. An invalid date never crashes the checker or the converter. It fails that row with a
  reason.
- E33. The pattern-based claim checks are retired: E19 and E25 (`check_claim_text`,
  `check_claim_leftover`, `CLAIM_FORMS`). E28 to E31 replace them. One checker now serves
  both fields.
- E34. Mutation run: switching off claim rendering (E28), the claim prose and whole-render
  checks (E29), or the own-provision rule (E30) makes at least one test fail.
- E35. The converter turns each claim's `text` in batches 01 to 03 into a `text_template`.
  Every claim whose rendered text changes, or that now fails, is listed by id before any
  rewrite. Each such claim gets a legal re-read, so the batches stay Ready.

E1 to E18 and E20 to E27 stay as they are and must stay green.

**Build result (2026-11-28).** Every row of the table above fails, along with its
neighbours, and an invalid date now fails the row instead of crashing the run. E19 and E25
are retired. Building turned up two false fails in house text, both now fixed. A number
word starting a sentence ("Eighteen months.") was refused in a period value; a capital
first letter is now allowed, though "Seventy-Two hours" still fails. "parts" failed as one
letter from "arts"; it is now exempt. 95 checker tests pass, and the mutation run kills 62
of 62. E35: the claims in batches 01 to 03 convert with no change in wording and no new
failure, so no claim needs a legal re-read. All three batches report 0 failing.

**Review round 2 (af56457), fixed within E29 and E30:**
- F9: a part a claim names must hold that claim's own quote. A Section 6(9) quote can no
  longer back "{ref:act-s6#1}", and a Rule 7(2)(b) quote can no longer back Rule 7(1),
  7(1)(a), 7(2)(a) or 7(2)(b)(i).
- F10: a lower-case letter or Roman numeral after "part(s)" is a part label ("part b",
  "parts b and z", "Part ii"), with "a", "mi" and "mix" exempt as ordinary words (round 3
  narrowed this; see below).
- A capitalised number word in a period value is allowed only at the start of a sentence.
- Claim prose now gets the invented-names check. Five claim texts written as title-case
  shorthand were reworded and listed in the changes reports.
- The converter keeps each claim's original text with the v2 answer, so a chain of
  rewrites reruns from the original.

112 tests pass, and the mutation run kills 66 of 66. Batches 01 to 03 report 0 failing.

**Review round 3 (f8c4a26), fixed within E29 and E30:**
- F10: the part-label check reads the head "part", "parts", "subpart" or "x-part", then any
  E4 mark but . ? ! (so "part–b", "part:b", "part, b" and quoted "part ‘b’"), then the
  label. After "parts", and anywhere in a list joined by commas, "and" or "or", every token
  is read and "a" is a label ("parts a and b", "parts a, b", "part a and b"). One or two
  letters are a label unless the token is a short word (of, in, is, to and the like, plus
  the Hinglish ka, ki, ke, ko, se, hi, na, ho). "a" right after the singular "part" is a
  label unless a word follows it ("See part a." fails; "in part a matter" passes). "mi" and
  "mix" stay exempt.
- F12: the converter puts each claim's original text back by its cite and quote, never by
  position. A claim with no saved original, a saved original with no claim, or an original
  saved without a key is UNRESOLVED and the run exits 1. The batch 01 and 02 v2 files were
  migrated once to the keyed form, while their positions still lined up.
- "e.g.", "i.e.", "etc.", "viz.", "cf." and "vs." no longer end a sentence, and an opening
  quote after a full stop still starts one.
- The quote-part error prints "Rule 7(2)(a)", not "Rule 7(2(a))".

Known gap: a label written onto the word ("partb") is not read as a reference.

121 tests pass, and the mutation run kills 77 of 77 (two of them converter mutants).
Batches 01 to 04 report 0 failing, and the converter reruns on 01 and 02 leave every row
and v2 file byte-identical.

## Fail closed on part (approved by Dilip on 2026-11-29)

Asked for by Dilip on 2026-11-29 ("Fail closed on part") after the PR #19 review at 926580b
returned Rethink. F10 survived two fixes. Each fix taught the label reader more English, and
each time a neighbour still passed. These pass at 926580b, in answers and claims alike:

| Kind | Prose that passes today |
|---|---|
| possessive | `part b's duty`, `part B's duty`, `Part B’s duty`, `part ii's duty`, `parts a's duty` |
| range | `part a to c`, `part a through c` |
| mark before "a" | `part-a`, `part—a`, `part: a` |
| "a" before a word | `Follow part a too.`, `See part a of the duty.` |
| run together | `partb` |

The review also found one regression and one optional fix:

- **F13.** Since round 3, "e.g.", "etc." and "vs." no longer end a sentence anywhere, so two
  sentences joined by one count as one for E10. `From {date:rules-r7}, report within
  {period:rules-r7|seventy-two hours} etc. See {ref:rules-r7}.` passes at 926580b and fails
  on main.
- **Converter.** When a restore is UNRESOLVED, the converter still writes its files. The
  second run then finds nothing wrong, and the only saved original can be lost.

Moving the repository out of iCloud showed one more hole. Python reads an iCloud placeholder
as an empty file without an error, and a batch with no rows reports "0 failing".

So "part" stops being read for labels. Like "section" and "rule" (E5), it becomes a
reference word that prose may not use, with a short list of English exceptions.

**Pass/fail checks**
- E36. In prose (the answer template and each claim's text template, with slots removed),
  a word that starts with "part", "subpart" or "sub-part", or ends in "-part", fails as a
  part reference. Two exceptions pass, matched case-insensitively:
  - these whole words: party, parties, partly, partial, partially, particular,
    particularly, participant(s), participate(s), participated, participating,
    participation, partner(s), partnership(s), part-time;
  - "part" or "parts" in one of these phrases, one space between words: "part of", "parts
    of", "part and parcel", "take part", "takes part", "took part", "taking part", and "in
    part" when a comma, semicolon, full stop or the end of the text comes straight after it.

  Every row of the table above fails, along with every round 2 repro and "in part b",
  "counter-part" and "in part because". Text a slot renders is not prose, so the
  Fourth Schedule's "Part B" through a `{ref:}` slot passes. "in part, because",
  "part-time", "counterpart", "partly", "apart" and "department" pass.
- E37. E36 replaces the round 2 and round 3 label reader: `PART_REF`, `PART_TOKEN`,
  `PART_JOIN`, `_part_labels_in`, the short-word list and the "a", "mi" and "mix" exemptions.
  The `{ref:}` part check in claims (E30, F9) stays as it is.
- E38. The sentence split behind E10 ends a sentence at every full stop, question mark or
  exclamation mark followed by a space or the end of the text, including after "e.g.",
  "i.e.", "etc.", "viz.", "cf." and "vs.". The abbreviation-aware split is used only to
  decide whether a word starts a sentence, for the capital rule. The F13 repro fails, and so
  do the same text with "e.g. Then" and with "vs.".
- E39. When any restore is UNRESOLVED, the converter writes no file and exits 1. The
  previous output and v2 files stay byte-identical, so the second run reports the same
  UNRESOLVED. This is the review's repro: run 1 on a copy with one claim's quote shortened,
  then run 2 on run 1's output.
- E40. A batch file that is empty, holds no rows, or is an iCloud placeholder fails the run
  with a reason and exits 1, in both the checker and the converter. So does a law file that
  yields no provisions. A batch can no longer report "0 failing" without checking a row.
- E41. Mutation run: each of these makes at least one test fail.
  - allowing every "part" word (switching off E36);
  - letting "in part" pass before any word;
  - putting the abbreviation-aware split back into the E10 split (E38);
  - writing files on UNRESOLVED (E39);
  - passing an empty batch (E40).
- E42. Batches 01 to 04 are run again. Two rows newly fail E36 and are reworded through the
  rewrites file, then get a legal fix check:
  - T-001: "The DPDP Act does not have a part with that number" becomes "The DPDP Act does
    not have a provision with that number" (see the build result for why the wording moved).
  - Q-00037: "Its parts start in stages" becomes "Its provisions start in stages".

  The seven uses of "part of", and "particular", "partly" and "parties", still pass. Any
  other row that fails is listed by id and reason before anything changes.

E1 to E18 and E20 to E35 stay as they are and must stay green, except the F10 label cases
in E29, which E36 now covers.

**Build result (2026-11-29).** Every row of the table fails, along with every round 2 and
round 3 repro, and the F13 repro fails with "etc.", "e.g.", "i.e." and "vs.". The old label
reader is gone (E37). The rendered Fourth Schedule "Part B" passes through `{ref:}`. Seven
tests that expected the round 3 behaviour were turned round, because E36 fails them closed:
"in part a matter of design", "Other parts follow.", "the Rules come in parts", "Both parts
mix." and "We did our part." now fail, as does "particles", a real word that E36 does not
list. 135 tests pass, and the mutation run kills 77 of 77. Nine new mutants replace the nine
retired label mutants: five for E36, one each for E38 and the checker's E40, and two in the
converter (E39 and its E40).

E42: only T-001 and Q-00037 newly failed. The T-001 wording in the plan, "has no provision",
failed the refusal lane check, which needs the plain "the Act does not". So the rewrite keeps
the reviewed sentence and swaps one word: "does not have a provision with that number". Its
`c_rewrites.json` entry was changed in place, so the row still reruns from its reviewed
original. The batch 01 v2 file stays byte-identical, and a second converter run leaves
batch 01 byte-identical. Q-00037 was written as a template, so its template and answer were
edited directly. Batches 01 to 04 report 0 failing.

## Fail closed on part, amendment for F14 (approved by Dilip on 2026-11-29)

Asked for by Dilip on 2026-11-29 ("Yes, send F14") after the round 4 review at cc7ac33
returned Fix first. The two phrase exemptions in E36 check the word before "part" but not
what follows it, so a label can follow the phrase. These pass at cc7ac33 and fail at
926580b:

| Exemption | Prose that passes today |
|---|---|
| "take part" | `They take part b.`, `Firms take part B duties.`, `She took part ii.`, `Taking part a is required.`, `They take part a, b and c.` |
| hyphen before the phrase | `re-take part b` |
| "in part" before a comma | `It applies in part, b.` |

**Pass/fail checks**
- E43. E36's two phrase exemptions tighten. Nothing else in E36 changes.
  - The word before "part" must stand alone. "take", "takes", "took", "taking" or "in" must
    have the start of the text, a space or a mark other than a hyphen before it. So
    `re-take part b` and `built-in part` fail.
  - "take part" passes only when " in", a comma, semicolon, full stop or the end of the text
    comes straight after it. "in part" passes only when a comma, semicolon, full stop or the
    end comes straight after it.
  - Either way, the next word after the phrase must not look like a label. A label here is
    a single letter, a Roman numeral ("ii", "iv", "mix"), "one", or a two-letter word that is
    not a short English word (am, an, as, at, be, by, do, go, he, if, in, is, it, me, my, no,
    of, oh, ok, on, or, so, to, up, us, we). For "take part in", the next word is the one
    after "in". The check fails closed: "in part, mix" fails though "mix" is English.

  Every row of the table fails, as do `They take part in b.`, `It applies in part, bb.`
  and `Firms take part. B duties follow.`. These still pass: `They take part in it.`,
  `They take part.`, `She took part.`, `Take part, as needed.`, `It applies in part`
  (the end of the text), `It applies in part, because of consent.` and `It applies in
  part; the rest waits.`.
- E44. Mutation run: each of these makes at least one test fail.
  - dropping the check on what follows "take part";
  - letting a hyphen stand before "take" or "in";
  - dropping the label check on the next word;
  - dropping the label check after "take part in".
- E45. Batches 01 to 04 are run again. Any row that newly fails is listed by id and reason
  before anything changes.

E1 to E42 stay as they are and must stay green.

**Build result (2026-11-29).** Every row of the table fails, as do the three extra cases
and "Firms take part the duties." The listed passes still pass. One sentence that passed
before now fails under the rule as written: "It is, in part, a matter of design.", because
"a" after the comma is a single letter. It moved to the round 3 "now fails" list. 136 tests
pass, and the mutation run kills 81 of 81, four of them new for E43. The first run left the
"what follows take part" mutant alive, because the label check also caught every case. The
added case "Firms take part the duties." kills it. E45: no row in batches 01 to 04 uses "take
part" or "in part", and all four report 0 failing.

## Strict side of part, and a fail-closed converter (approved by Dilip on 2026-11-30)

Asked for by Dilip on 2026-11-30 ("Yes, send them") after the review of 013ab14, merged as
cb1a2d2. Three findings, all from the review records:

- **F17.** E43's label check fails ordinary English after the two phrases. Today these fail:
  "They take part in a hearing.", "They take part in one audit.", "They take part in AI
  work.", "It applies in part, I think." and "They take part. A notice follows."
- **F15.** E36 fails real words. "third-party", "counter-party" and "multi-party" fail
  through the hyphen prefix, and "particulars" fails, though the Rules use it five times.
- **P1 and A2.** The converter writes rows it should not. If `<name>_v2_answers.jsonl` is
  missing, it takes the rendered text as the reviewed original. Run on batch01 with the v2
  file moved aside, it exits 1 but still writes all three files, and answer_v2 changes on
  10 of 50 rows (P1). It also writes rows that fail the checker or raise UNRESOLVED, and
  with the README's in-place usage that overwrites the batch (A2).

**Pass/fail checks**
- E46. The next word after "take part in" fails only if it reads as a label on its own. A
  label here is a bracketed token such as "(b)", a single letter other than "a", "A" or
  "I", or a Roman numeral other than "i" and "I". "a", "A", "I" and "one" pass only when
  another word follows that is not "to", "through", "and" or "or". Two-letter words such as
  "AI" pass here. So "They take part in a hearing.", "They take part in one audit." and
  "They take part in AI work." pass. "They take part in b.", "They take part in (b).",
  "They take part in ii." and "They take part in a to c." fail.
- E47. After "in part" or "take part" and a mark, E43's label check stays, with two
  exceptions for a new sentence or a first person:
  - after a full stop, a capital "A" or "I" passes when another word follows that is not
    "to", "through", "and" or "or";
  - after a comma or semicolon, a capital "I" passes on the same terms.

  So "It applies in part, I think." and "They take part. A notice follows." pass. "It
  applies in part, b.", "It applies in part; ii.", "It applies in part, (b).", "It applies
  in part, — b.", "Firms take part. B duties follow." and "They took part, a too." fail.
  Every F14 repro still fails.
- E48. These stay as accepted strict fails, for Dilip to keep or reopen: a lower-case "a"
  after "in part," ("It is, in part, a matter of design."), "in part because" with no
  comma, "particles", and "in part, mix". None appears in batches 01 to 04.
- E49. A word made of a hyphen prefix and a word on E36's list passes: "third-party",
  "counter-party", "multi-party", "third-parties". "particulars" joins the list. A prefix
  before "part" itself still fails: "counter-part", "mid-part b", "counter–part b" and "It
  is re-take part.".
- E50. The converter writes nothing, and exits 1, unless every row passes the checker,
  none is UNRESOLVED, and every row that already has an `answer_template` has its saved v2
  original (an `answer_v2` in the row or in `<name>_v2_answers.jsonl`). The batch file, the
  v2 file and the changes report stay byte-identical. The FAIL and UNRESOLVED lines still
  print. Each path gets a test: a check failure, an UNRESOLVED template and a missing v2
  file. Running on batch01 with its v2 file moved aside writes nothing.
- E51. Mutation run: each of these makes at least one test fail.
  - reading "a", "A", "I" or "one" after "take part in" as a label (E46);
  - letting any letter pass after "take part in" (E46);
  - dropping the capital "A" and "I" exceptions (E47);
  - letting the capital exceptions pass before "to" (E47);
  - dropping the hyphen-prefix allowance (E49);
  - writing despite a failing row (E50, A2);
  - writing despite a missing v2 original (E50, P1).

  Batches 01 to 04 are run again, and any row that newly fails is listed by id. The stale
  docstring of `_part_word_ok` is brought up to date (F19).

E1 to E45 stay as they are and must stay green, except where E46, E47 and E49 now let the
cases above pass.

**Build result (2026-11-30).** Every F17 and F15 example now passes. Every F14 repro, every
case listed to keep failing and the F18 additions still fail. The E48 strict fails stay,
each pinned by a test. 140 tests pass, and the mutation run kills 88 of 88: five new for
E46, E47 and E49, two for E50, and the E39 mutant changed to the new signature. The first
run left the E39 mutant alive, because its test row also failed the checker. That test now
stubs the checker, so only the restore can block the write. E50 on real data: run on a copy
of batch01 with no v2 file beside it, the converter reports 50 missing originals, exits 1
and writes nothing, and the real batch01 files stay byte-identical. Normal reruns on
batches 01 and 02 leave all six files byte-identical. Batches 01 to 04 report 0 failing.

## Drop the take part and in part exceptions (approved by Dilip on 2026-12-01)

The review of PR #20 at 2bd6da1 found labels leaking through the relaxed exceptions, the third
time a label has come in through a "part" exception (F10, F14, now F21 to F23). On Dilip's
instruction the review session decided: drop both exceptions. **E52.** "take part" (takes,
took, taking) and "in part" always fail in prose; writers use "participate" and "partly".
E43's phrase rules, E46 and E47 are withdrawn, with their constants and helpers. E49
("third-party", "particulars"), "part of", "parts of", "part and parcel" and E50 stay. Every
case E43, E46 and E47 let pass ("They take part in a hearing.", "It applies in part, I
think.", "in part, because" and the rest) moves to the accepted strict fails. Batches 01 to 06
use neither phrase, and all are rerun on the new checker. Mutation run: allowing either phrase
again makes a test fail. These all fail:

- F14: "They take part b.", "Firms take part B duties.", "She took part ii.", "Taking part a
  is required.", "They take part a, b and c.", "It is re-take part b.", "It applies in part, b."
- F21: "They take part in — b.", "They take part in “b”.", "They take part in: b."
- F22: "They take part in a b.", "They take part in one ii.", "It applies in part, I b.",
  "They take part. A B applies."
- F23: "They take part in bb."

**Build result (2026-12-01).** E43's phrase rules, E46 and E47 are removed with their constants
and helpers. Every F14, F21, F22 and F23 repro fails. The cases those rules let pass now fail
as accepted strict fails. "participate" and "partly" pass, as do "part of", "parts of",
"part and parcel", "third-party" and "particulars". 140 tests pass. The mutation run kills 81
of 81: eight mutants for the withdrawn rules are gone, and one for E52 is new. Batches 01 to
06 report 0 failing at check dates 2026-12-01 and 2027-06-01.

## Close the "part of" gap (approved by Dilip on 2026-12-13, revised and amended 2026-12-14)

E36 let "part of" and "parts of" pass whatever followed, so "It is part of b.", "Parts of b and
c apply." and "It is part of iv." passed, and so did "It is part and parcel of b.". A first fix
(a list of words allowed after "part of", and a label check after a determiner) was built in PR
#27 and failed both reviews: labels still came through after two spaces, punctuation, quotes,
dashes, a second determiner, a number word or a word in between. This was the fifth fix to the
"part" heuristic, so under REVIEW.md it became an allow-list of the exact phrases the data uses.

- **E53 v2.** "part" (or "Part") passes only as the start of one of these phrases, with single
  spaces and in this case: "part of a class", "part of another", "part of the Act", "part of the
  DPDP Act", "part of the Data Principal", "part of the design". These are the only uses in
  batches 01 to 06. "parts of", "part and parcel" and every other "part of" fail. The error
  message lists the six phrases.
- **E54 v2.** After the phrase, the checker skips spaces and marks to the first word, stopping at
  a sentence end. That word may not be shaped like a label. A possessive "'s" right after the
  phrase is skipped first.
- **E54 amendment (round 2 review, approved by Dilip on 2026-12-14).** The label shapes come from
  the labels the law text uses: one letter, a doubled letter, "z" plus a letter (the Act's (za)
  and (zb)), "ob", or a valid roman numeral. A . ? or ! is a sentence end only before a space, a
  quote or the end of the text, so "It is part of the Act.iv applies." fails. A slot is already
  read as a space before this check, so the word after a slot is checked too.

These pass: "It is part of a class.", "Part of a class applies.", "It is part of another, and
gains a reference.", "It is part of the Act, from the date of the notification.", "It is part of
the DPDP Act and Rules.", "It is part of the Data Principal's notice.", "It is part of the
design." and "It is part of the design. A notice follows.". Every
leak both reviews reported fails, as do labels after an allowed phrase ("It is part of the Act
b.", "It is part of the Act; b."), the phrase with each of thirteen separators before a label,
near misses ("the act", "a classes", two spaces), the Act's own labels after a phrase ("It is
part of the Act; zb.", "Part of a class za applies.") and a full stop with no space after it. Accepted strict fails: "Parts of the notice
are late.", "Part of it is late.", "It is part of any civil claim.", "It is part of their duty.",
"It is part and parcel of the duty.", "It is part of the Data Protection Board's work.", "It is
part of the design a firm uses.", and the earlier GOOD sentences "Part of it applies.", "Parts of
it apply.", "Some parts of it follow.", "It is part of the duty.".

**Build result (2026-12-14).** The new tests failed before the rule was in. 144 tests pass across
the folder (122 in the checker's file). The mutation run kills 84 of 84; the three new mutants let
any "part of" pass (E53 v2), drop the label check (E54 v2), and check only after plain spaces (E54
v2). All 37 leak sentences from both reviews of 3bdac98 fail. Batches 01 to 06 report 0 failing at
check dates 2026-12-01 and 2027-06-01, with no row reworded.

**Amendment build (2026-12-14).** The new tests failed before the change. 144 tests pass across
the folder. The mutation run kills 86 of 86; the two new mutants drop the za, zb and ob shapes, and
treat any full stop as a sentence end. Every leak from rounds 1 and 2 fails, and every must-pass
sentence passes. Batches 01 to 06 report 0 failing at check dates 2026-12-01 and 2027-06-01.
