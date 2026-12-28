# Intent: plain answers for the public

**Status:** accepted (Dilip, "Approve, build", 2026-12-27)
**Owner:** Dilip Sahu
**Date:** 2026-12-27
**For:** a person in India with no legal training, at the moment something happened to their data: a bank says it leaked, a shop asks for a phone number, a company will not delete an account

## Problem

The public site speaks to businesses first. Its opening line asks "what happened", but the
five choices are a company's problems ("We had a data breach", "A customer withdrew
consent"), and each one answers with long passages of gazette text. A person whose own data
leaked has to read law before they understand anything, and nothing tells them what they are
owed, what to do next, or whether it applies yet. The site also has no search.

Dilip approved a mockup of the change on 27 December 2026
(`staging/design-prototypes/wiki-redesign-v2/`, kept on his Mac), including its draft wording
for one answer.

## Goals

### G1: A member of the public finds their question from the front page
Someone who types or picks an everyday question reaches the right answer or the right
provision without knowing a legal term.

### G2: One question is answered in full, in plain words
"What happens if my personal data is breached?" says who must tell you, what they must say,
what you can do, and what is not settled.

### G3: Every statement can be checked against the law in one step
A reader can see the exact words of law behind each part of an answer, and those words match
the gazette text.

### G4: No answer claims more than is confirmed
Each answer says what is in force, what is not, and what has not been confirmed, and stays
right as dates pass. Wording changes only with Dilip's approval.

### G5: Businesses lose nothing
Everything the front page offers organisations today stays public, and old links still work.

## Non-goals

### NG1: Answers to the other three questions
They open the law itself, and say so. Each needs its own wording and legal check.

### NG2: Answers written by a model on request
Unchanged from the platform plan (its NG2). Every word here is written ahead and approved.

### NG3: Updates, cases and outside commentary
There is no reviewed content yet, and outside commentary is still Dilip's open question.
No empty section or menu item is shown for them.

### NG4: Hindi pages
Search accepts a few common Hinglish words; the pages stay in English this cycle.

### NG5: Recording what people search for
No analytics, cookies or stored queries. This keeps the privacy notice true as it stands.

## Assumptions

### A1: People arrive with a question about themselves, not a section number
- validate_by: five people outside SaralPrivacy try the preview before release (Dilip picks them)
- if_wrong: the order of the front page changes; the answer page stands

### A2: The draft breach wording survives a legal check
- validate_by: Dilip checks each line against the cited words before the release, at E6
- if_wrong: the wording is corrected and approved again; no page ships without it

### A3: The start dates of the Act's sections can be confirmed later without a rewrite
- validate_by: the test that fills in a made-up date and reads the page (E7)
- if_wrong: the date lines are written by hand and go stale

### A4: Moving the business content does not break what people have saved or linked
- validate_by: E2 opens each old link form on the preview
- if_wrong: the business content stays on the front page, below the questions

## Success criterion

- leading: on the preview, at least 4 of 5 first-time readers can say, within two minutes and
  unaided, who must tell them about a breach and that the Rule is not in force yet; checked
  before release
- lagging: the breach answer page is indexed and draws at least 50 search impressions in the
  8 weeks after release, read in Google Search Console (which Dilip still has to connect)

## Rollback

The change is static pages with no stored data. Reverting the merge restores today's front
page at the next deploy. The new page addresses would then return "not found"; if search
engines have picked them up, they get a redirect to the front page.
