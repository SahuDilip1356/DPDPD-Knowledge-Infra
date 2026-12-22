# Intent: dpdpa.wiki v2, question first

**Status:** accepted (Dilip, "Approve both", 2026-12-22)
**Owner:** Dilip Sahu
**Date:** 2026-12-22
**For:** a founder, clinic owner, HR manager or product lead who arrives with something that
happened at their desk today (a breach, a withdrawn consent, a new sign-up form) and wants to
know what the law says about it, without knowing which section to open.

Prototype: https://claude.ai/artifact/4m6VFv7erEy8ick2T4mgaq (three screens: home,
Section 8, the Act as a map).

## Problem

dpdpa.wiki today opens like a textbook: a course to start, an Act to read, cards that
describe the reference material. A visitor who arrives with a situation has to guess the
section, open it and read the whole text to find the two lines that answer them. The
provision pages show "Plain-language note pending" on all 75 provisions, and their
"Questions people ask" lists carry tags that are partly wrong (Section 7, legitimate uses,
lists a question about breach timelines). The home page leads one card with a penalty
amount and claims a "bi-temporal" history the site does not offer.

The site already holds what a better answer needs: the gazette text of every provision,
the 32 definitions, the start date of every Rule, and 511 checked answers whose evidence
is quoted word for word from the gazette with a hash.

## Goals

### G1: A visitor with a situation reaches the law that answers it in one step
From the home page, choosing a situation shows the lines of the Act and the Rules that
answer it, each with its provision, without opening another page.

### G2: Every line of law on the site is the gazette's own words
Anything shown as law is verbatim text of a provision, carries that provision's number and
its start date, and links to the provision page. No model-written summary is shown as law.

### G3: A provision page explains its own words and connections
A reader of any provision sees the definitions of the terms it uses, the provisions most
often read with it, and the checked questions it answers, on the same page.

### G4: A reader can see the whole Act at once
One page lays out the nine chapters and 44 sections, and any section is one step away.

### G5: A reader can see what applies now and what applies later
The site shows the Rules' three start dates and which Rules start on each.

### G6: Nothing on the site says something unfinished or unsupported
No "pending" placeholders, no mis-tagged questions, no penalty amount used as a hook, no
claim about features the site does not have.

## Non-goals

### NG1: Model-written answers on the public site
Ask stays in the workspace until the small-model work (Ask SLM spec) passes its evals.

### NG2: Writing the plain-language notes
The notes need their own writing and legal-check process. This cycle only stops showing
"pending".

### NG3: Hindi or other languages
A real need, a separate cycle. No "हिन्दी soon" label ships.

### NG4: Analytics, cookies or any new data collection
The privacy notice says reading the site sets no cookies. That stays true.

### NG5: A page per checked answer
Questions are listed on provision pages as text. Answer pages are a later decision.

## Assumptions

### A1: The evidence quotes in the checked answers are verbatim gazette text
- validate_by: the build fails if any quote shown on the site is not found in its
  provision's text (whitespace aside); 5 situations checked by hand in the prototype
- if_wrong: the quote is dropped from the site and the answer is flagged in the corpus

### A2: "Cited together in checked answers" is a fair guide to what to read together
- validate_by: Dilip reads the top three for ten sections before release and marks each
  sensible or not; at least 25 of 30 sensible
- if_wrong: the "Read it with" panel ships only for sections that pass, or not at all

### A3: The Rules' start dates in the law file are right
- validate_by: each of the three dates is checked against the text of Rule 1 before release
- if_wrong: the band is held back; dates are corrected at source

### A4: Visitors think in situations, not section numbers
- validate_by: the hallway test in the success criterion
- if_wrong: the situation picker moves below the fold and the map leads

### A5: Search Console access exists for dpdpa.wiki
- validate_by: Dilip confirms access before release
- if_wrong: the lagging measure becomes Vercel's request counts for /act and /rules pages

## Success criterion

- **Leading (within a week of the preview):** in a hallway test with five people who have
  not seen the site, at least four find the law for a given situation (one of the five on
  the home page, one not) in under 60 seconds, timed on a phone.
- **Lagging (four weeks after release):** clicks from search to /act and /rules pages are
  higher in the four weeks after release than in the four weeks before, in Search Console.

## Rollback

Every change is static pages and committed data files. Revert the merge commit and Vercel
redeploys the previous build. No stored data changes.
