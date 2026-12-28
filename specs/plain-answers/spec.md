# Spec: plain answers for the public

**Status:** accepted (Dilip, "Approve, build", 2026-12-27)
**Intent:** ./intent.md
**Date:** 2026-12-27

## Behavior

The front page opens with a search box and six everyday questions. One of them, about a data
breach, opens a page that answers it in plain words. Each part of the answer carries a label
naming the provision it rests on; choosing the label shows that provision's own words with
the matching phrase marked. The page says which of its provisions are in force, which are
not, and which are unconfirmed, and works this out from the law record each day. The other
five questions open the law itself, and say so. What the front page offers organisations
today moves to a page of its own.

## UX flow

```text
Current
Person opens the site
└─ sees "Tell us what happened" and five business situations
   └─ the situation picker
      └─ long gazette passages, no plain words, no search

Desired
Person opens the site
└─ sees a search box and six everyday questions
   └─ the front page
Person types "my data was leaked", or picks the breach question
└─ search lists the breach answer first; the question opens it directly
   └─ the search box, the question list
Person reads the answer
└─ sees the short answer, then whether it applies today
   └─ the answer page
Person chooses a label such as "Rule 7(1)(b)"
└─ the law's words show with the phrase marked: beside the answer on a wide screen,
   under the sentence on a phone
   └─ the law panel
Person picks one of the other five questions
└─ goes to that section of the law
Organisation opens "For organisations"
└─ sees the five situations, the course, the assessment, the common questions and the
   checklist sign-up that are on the front page today
   └─ the organisations page
```

## Contracts

**Public addresses**

| Address | Shows |
|---|---|
| `/` | front page |
| `/questions/personal-data-breach` | the breach answer |
| `/for-organisations` | what the front page offers organisations today |
| `/#sit-<id>`, `/#assessment`, `/#checklist` | forwarded to the same place on `/for-organisations` |

Every address that is public today stays public.

**Answer record**, one per question:

```text
slug            text, used in the address
question        text
sections[]      { heading, blocks[] }
blocks[]        { kind: paragraph | list | when, text | items[], cites[] }
cites[]         { provision, unit (none when the provision has no sub-sections),
                  clause (optional), words }
approved        { by, on, fingerprint } or empty
```

`words` is an exact run of the named passage. `when` blocks hold no dates: the page works them
out from fixed status templates. `fingerprint` covers every reader-visible word and citation in
the record, and the status templates.

**Build failures**, each naming the question and the citation: `unknown provision`,
`unknown unit`, `unknown clause`, `words not in the law`, `passages out of date`,
`not approved`, `changed since approval`.

## System context

- **The law record** (existing, committed): the gazette text and each Rule's start date. The
  Act's sections have no date because none is confirmed.
- **The answer records** (new, committed): wording and citations, approved by Dilip.
- **The build** reads both, stops on any failure above, and writes finished pages. It publishes
  a draft only when it has been told in so many words that this is a preview.
- **The reader's browser** shows those pages, marks the cited words and runs the search.

| Data | Kept where | Leaves the reader's device |
|---|---|---|
| Words typed in search | the page's memory, until it closes | no |
| Email typed in the checklist form | unchanged from today | as the privacy notice says |

Trust boundaries: the reader's typed text is shown back to them, so it is treated as plain
text. The answer records are written by people and models, so the build checks them against
the law record and the approval.

## Alternatives considered

| Choice | Chosen | Rejected, and why |
|---|---|---|
| Who the front page serves first | the public, with a page for organisations | both side by side: the mockup and the live page show two audiences crowd each other out |
| How many questions to answer now | one | all six: five more legal checks before anyone sees anything |
| Questions with no answer yet | open the law and say so | hide them (the site looks empty), or "coming soon" (an empty promise) |
| Where the law's words appear | beside or under the sentence | a link to another page: readers lose their place |
| Search | on the page, from a fixed list | a search service: sends people's private questions to a third party |
| Start dates | worked out daily from the law record | written by hand: goes stale on 13 May 2027 |
| A count of days to a start date | not shown | the house rule against countdowns on compliance pages |

## Risks & mitigations

| # | Risk | Type | Mitigation | Status | Tested by |
|---|---|---|---|---|---|
| K1 | A plain sentence says more than the law | legal | per-line legal check, approval tied to the exact wording | open until E6 | AC5, AC6 |
| K2 | A reader acts on a right that is not in force | legal | status shown in the answer and beside the steps | mitigated | AC7 |
| K3 | Someone's private question leaks through a web address or a log | privacy | search runs on the page and never changes the address | mitigated | AC9 |
| K4 | Search engines drop the front page's common questions when they move | reach | they keep their structured data on the new page | accepted | AC11 |
| K5 | The breach answer reads as advice for a live incident | legal | "not legal advice" and "other laws are not covered" on the page | mitigated | AC3 |
| K7 | A page not rebuilt for months misstates what is in force | legal | the page states the day its status was worked out for | mitigated | AC7 |
| K8 | A device clock set ahead shows a Rule as in force early | failure | none; the start date itself is always shown | accepted | AC7 |
| K9 | Unapproved wording is merged and blocks every later release | failure | the pull request check fails first | mitigated | AC6 |
| K6 | Law text in the record ends with a stray chapter heading | failure | the passage shown stops before it | mitigated | AC5 |

## Boundaries

- Always: take law text only from the law record; run the whole site test suite before a task
  is marked done; keep the full answer readable with scripting off.
- Ask first: any change to approved wording; any new question on the front page; any new
  address or menu item beyond this spec; adding a dependency.
- Never: write a date for a section of the Act that is not confirmed; send or store what a
  reader types in search; show a section with no content; edit the gazette text.

## Acceptance criteria

### AC1: The front page starts with a question
- traces: G1
- given: a screen of 1280 by 800, or a phone 375 wide
- when: the front page opens
- then: the headline, one sentence and the search box are on the first screen; six questions
  follow, one marked "Answered in plain words" and five naming the section they open; then a
  sample of the breach answer beside the law's words, "What applies when", "Read the law
  itself" and "If you run an organisation"; all of it is in the page before any script runs.
  The sample is taken from the approved answer, so it cannot differ from it

### AC2: The business content moves whole, and old links still land
- traces: G5
- given: today's front page
- when: a reader opens `/for-organisations`, or an old link `/#sit-breach`, `/#assessment`
  or `/#checklist`
- then: the page has the five situations with their lines, the journeys, core material,
  course, assessment, trust points, common questions and checklist form with its privacy
  notice, worded as today; with scripting on, the three old link forms, and no other, open
  the matching part of it. With scripting off a reader stays on the front page, which links
  to `/for-organisations`

### AC3: The breach answer is complete without a script
- traces: G2, G4
- given: a browser with scripting off
- when: `/questions/personal-data-breach` opens
- then: it shows the short answer, what the message must say, what you can do, what counts as
  a breach and the 72-hour section, then every cited passage in full; it says it is not legal
  advice and covers only this Act and its Rules

### AC4: A label shows the law behind its sentence
- traces: G3
- given: the breach answer with scripting on
- when: a reader clicks, taps, or presses Enter or Space on a label
- then: the provision's name, title, start-date line and words show with the cited phrase
  marked, beside the answer above 900 pixels wide and under the sentence below that; the label
  is announced as expanded; Escape or Close returns focus to the label; "Read all of" opens
  the full passage, and "Back to the answer" returns to the label

### AC5: Quoted words match the gazette text
- traces: G3
- given: an answer record that cites an unknown provision, unit or clause, or words that are
  not in that passage, or a law record changed since the passages were taken
- when: the site is built
- then: the build stops and names the question, the citation and the reason; no shown passage
  carries a chapter heading from the next part of the law

### AC6: Only approved wording is published
- traces: G4
- given: an answer record with no approval, or one changed by a single word or citation since
  its approval
- when: the site is built, and nothing says the build is a preview
- then: the build stops with `not approved` or `changed since approval`, and the pull request
  check fails the same way before anything is merged; a build marked as a preview shows the
  page with a visible "Draft wording" line and one instruction to search engines not to list it

### AC7: Status follows the dates in the law record
- traces: G4
- given: the breach answer one minute before and one minute after midnight in India at the
  start of 13 May 2027, and with test dates set for some and for all of the Act's sections
- when: the page is read on each, with and without a script
- then: before the date it says Rules 7 and 14 apply from 13 May 2027 and are not in force yet;
  after it says they are in force; without a script it states the day the page was made, so it
  stays true if the site is not rebuilt; the page never works from a day before it was made; while a cited section of the Act has no date it says
  the start is not confirmed; with a date it states it; the note beside "What you can do"
  follows the same rules; no page counts down to a date in any wording

### AC8: Search finds everyday questions
- traces: G1
- given: the ten searches listed in E8
- when: each is submitted
- then: the expected item is first, and each result shows its kind (plain answer, the Act, the
  Rules, definition) and its date line; at most six show

### AC9: Search is safe and private
- traces: G1, G4
- given: an empty search, one with no match, one of 5,000 characters, and one containing markup
- when: each is submitted
- then: the reader is told what to do next in the first two; the page answers within 100
  milliseconds; markup shows as plain text; nothing typed is sent, stored or put in the
  address; with scripting off the button opens the Act and sends nothing typed

### AC10: Every menu item leads to content
- traces: G1, G5
- given: any public page
- when: its menu and footer are read
- then: the menu is Questions (the front page), The Act, The Rules, Glossary, Course, For
  organisations;
  certification and the assessment are in the footer; every internal link resolves

### AC11: Search engines see the new pages
- traces: G1, G5
- given: a release build
- when: the pages are read without a script
- then: both new pages are in the sitemap with one main heading, a unique title, description
  and address; the common questions' structured data is on `/for-organisations` and no longer
  on `/`; no address listed today is missing

### AC12: Anyone can use it, on a slow phone too
- traces: G1, G2
- given: the three pages at 375, 768 and 1280 pixels, and at 200% zoom
- when: used by keyboard, by touch and with a screen reader
- then: nothing scrolls sideways; controls are at least 44 pixels high, citation labels by
  their tap area; text contrast is at least 4.5 to 1; every control is named; nothing moves
  when reduced motion is on

### AC13: A second question is answered the same way
- traces: G1, G2, G3
- given: the approved answer "Can I ask a company to delete my data?" (evals-deletion.md)
- when: a reader opens it, finds it by search, or picks it on the front page
- then: checks E1 to E11 in evals-deletion.md hold; the breach answer keeps its words and its
  approval; a cited Schedule to the Rules follows the start date of the Rule that brings it in; a plain
  answer appears in search only when the reader types one of its own words, never for words in its
  title alone (Dilip, 28 December 2026)

### AC14: A third question is answered, and the front page stays light
- traces: G1, G2, G3
- given: the approved answer "Can I take back my consent?" (evals-consent.md)
- when: a reader opens it, finds it by search, or picks it on the front page
- then: checks E1 to E12 in evals-consent.md hold; the other two answers keep their words and
  approvals; the front page loads each answer's title only, plus its one sample sentence; search
  asks subjects in a fixed order (search-topics.json) and the first that fits wins, never by adding
  up points between them (Dilip, 28 December 2026)

### AC15: A fourth question is answered, and it gives way in search
- traces: G1, G2, G3
- given: the approved answer "Can I see the data a company has about me?" (evals-see.md)
- when: a reader opens it, finds it by search, or picks it on the front page
- then: checks E1 to E12 in evals-see.md hold; the deletion and consent answers change by one
  approved sentence; in search the new answer comes after every other subject, and shows only when
  nothing but its own words was typed (Dilip, 28 December 2026)

## Non-functional

- Largest paint within 2.5 seconds, layout shift at most 0.05 and total blocking time at most
  200 milliseconds on a mid-range phone profile.
- The search list is at most 30 KB compressed and loads only when search is first used.
- No new dependency, cookie or third-party request.

## Out of scope

Answers to the other two questions, model-written answers, updates, cases, outside
commentary, Hindi pages, search logging, confirming the Act's start dates.

## Replaces

In `specs/wiki-v2-question-first`: AC1, AC2 and AC4 now describe `/for-organisations`; AC11 loses
its count of days, and lists the Rules and Schedules one by one on `/act` only; AC12 now covers both pages. In `specs/dpdpa-wiki-platform`, AC10 adds Updates
and Sources to the menu when those pages exist, and will extend this spec's AC10 then.

## Open questions

- Q1: resolved 2026-12-27. Dilip approved all the breach wording (evals.md).
- Q2: Which five people try the preview. Owner: Dilip. By: when the preview is up. Blocks the
  leading measure, no AC.
