# Checks for the page on complaints

Approved by Dilip on 29 December 2026 ("Approved."), before the build.

The page is `/questions/complain`. Its wording, 30 lines and the title, was approved on 29 December 2026. Risk: high, because these are legal statements under SaralPrivacy's name.

## Why the Act's start dates come with it

The new page says your right to complain starts on 13 May 2027. Today the law panel beside it would say "Start date still being checked" for the same sections, and the four live answers would still say the dates are not confirmed. So the build has two parts. The dates go first, in their own pull request, because they also correct four live pages and can be reverted alone:

1. **Dates.** The site shows the Act's start dates from the Gazette (G.S.R. 843(E), 13 November 2025). They are the dates Dilip approved for Ask on 23 December.
2. **Page.** The complaints answer goes on.

## Part 1: dates

| # | It passes only if | How it is checked |
|---|---|---|
| D1 | All 44 sections and the Act's Schedule carry the Gazette dates. One wrong or missing date stops the live build. | Test against a separate hand-written list, and a real build with a wrong date |
| D2 | Sections 1, 6, 27 and 44, where parts start on different days or a part has no date, show each part's own date. | Test, the day before and the day of each date |
| D3 | The four live answers change only in their date notes and the date lines beside the law. Their approvals hold, renewed for C7. | Fingerprints, and page text before and after |
| D4 | No public page still says the Act's dates are being checked or are not confirmed. | Search of every built page |
| D5 | The only new sentences are the ones listed below, C1 to C19 included. | Page text before and after |
| D6 | The privacy notice does not change by one word. | Page text before and after |

### New sentences, approved

| Where | Today | New |
|---|---|---|
| Front page and Act page, "What applies when" | The Rules start in three steps. We are still checking when each section of the Act starts, so sections show no date yet. | The Rules start in three steps. The sections of the Act start on the same three dates. Each section's page shows its own. |
| For organisations, under the situations | The Act's own start dates are still being checked against the notification, so its sections carry no date here. | The date beside each line is when that section or Rule starts. |
| Section 1 | no date | Section 1(2) has applied since 13 November 2025. |
| Section 6 | no date | Applies from 13 May 2027. Section 6(9) applies from 13 November 2026. |
| Section 27 | no date | Applies from 13 May 2027. Section 27(1)(d) applies from 13 November 2026. |
| Section 44 | no date | Section 44(1) and (3) have applied since 13 November 2025. Section 44(2) applies from 13 May 2027. |

The other sections show "In force since" or "Applies from" and the date, as the Rules do now.

### What the four live answers will say

These sentences come from templates already approved. On the deletion page, for example:

- **Today:** "We have not yet confirmed when the sections of the Act start."
- **New:** "Section 2 has applied since 13 November 2025. Section 3, Section 4, Section 6, Section 7, Section 8, Section 12, Section 13, Section 15, Section 17, Section 27 and Section 28 apply from 13 May 2027."
- **Beside the steps, today:** "We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027."
- **New:** "You cannot use these steps yet. Section 13, Rule 14, Section 27 and Section 28 apply from 13 May 2027." This note disappears on 13 May 2027.

### Wording fixes that go out with the dates, approved

Approved by Dilip on 29 December 2026 (C1 to C14: "Approve all 14"; C15 to C19: "Approved"). C15 and C18 replace two C9 openings, and C19 replaces C6. The legal check found these lines wrong or misleading once the dates are known.

| # | Where | New wording |
|---|---|---|
| C1 | Module 1, other laws | From 13 May 2027 the IT Act will no longer carry the provision numbered 43A. Until then it still does. |
| C2 | Same lesson, short version | the IT Act loses its data-protection compensation provision on 13 May 2027 |
| C3, C4 | Same lesson, figure | Omitted from 13 May 2027 / From 13 May 2027, also names "the Digital Personal Data Protection Act, 2023" |
| C5 | Same lesson, full text | From 13 May 2027, Section 44(2) amends … will be omitted … will also name … will be omitted |
| C6 | Module 1, who makes the rules, twice | both Houses together may modify or annul it |
| C7 | The steps note on every plain answer | You cannot use these steps yet. |
| C8 | Modules 2 and 6, three places | before 13 May 2027, when Section 5 starts |
| C9 | For organisations, seven common questions | each opens with the date it applies from |
| C10 to C13 | Modules 1 and 2 | the Act's sections start on the same three dates; Sections 4 to 8 on 13 May 2027, except Section 6(9) |
| C14 | For organisations, opening | with the section or Rule beside every line and the date it applies from |
| C15 | For organisations, Data Protection Officer | Only if you are a Significant Data Fiduciary, and only from 13 May 2027. The officer has to be based in India and answerable to the board of directors or equivalent. From the same date, every Data Fiduciary must publish the contact details of someone able to answer questions about processing. |
| C16 | Module 1, first lesson | Second, the Act and the Rules start on the same three dates, but each has its own notification. |
| C17 | Module 1, figure on other laws, caption | The words in quotation marks on the right are from Section 44. The dates come from the notification that starts it. |
| C18 | For organisations, children's data | Anyone under 18 is a child. From 13 May 2027, verifiable consent from a parent or lawful guardian is required before processing. From the same date, tracking, behavioural monitoring and targeted advertising directed at children are prohibited, though the Government may exempt certain classes of Data Fiduciary. |
| C19 | Module 1, who makes the rules, twice | it can be modified or annulled only if both Houses agree |

C7 is part of every answer's fingerprint, so each approval was renewed on 29 December 2026 with no other word changed. The check is `tests/date-wording.test.js`. It also fails if the C7 note ever shows on a day when any step can be used.

### Changes from the second-model review, approved

Approved by Dilip on 29 December 2026 ("Approve all three"). No sentence of ours changes.

| # | Where | Change |
|---|---|---|
| M1 | Complaints and "Can I see the data a company has about me?" | The Section 17(2)(a) quote starts at "The provisions of this Act shall not apply", so a phone shows the "not" |
| M2 | Breach answer, first sentence | One more label, Section 17(1), quoting "The provisions of Chapter II … shall not apply where—" |
| M3 | Every whole Section 27(1), at the foot of an answer and in the panel on a wide screen | Applies from 13 May 2027. Section 27(1)(d) has applied since 13 November 2026. |

## Part 2: page

| # | It passes only if | How it is checked |
|---|---|---|
| E1 | The page shows exactly the 30 approved lines, in order. One changed word stops the live build. | Test, and a real build with one word changed |
| E2 | The words of the four live answers do not change, apart from the dates in Part 1. | Fingerprints, and page text before and after |
| E3 | Every quote is in the law file, every passage is shown whole, and no sentence shows the same label twice. Each quote keeps its "not", its "where" or its condition. | Citation check and tests |
| E4 | The date note is right the day before and on 13 May 2027. It takes its date from the law file. If Sections 13, 27 and 28 stop sharing that date, the build stops. The dates written into K24 and K25 must match the law file too. | Test, and a real build with a wrong date |
| E5 | The front page asks "Where do I complain about how a company handles my data?" and opens the new answer. The other five questions and the breach sample stay the same. | Test and browser check |
| E6 | Every search in the table below gives the result shown first. All earlier search tests pass, except those that expect Section 13 for a complaint. | Test |
| E7 | In the 473 trial searches, only searches that open Section 13 today move, and they move only to the new answer. | Test, before and after |
| E8 | The front page downloads no text from the new answer or its law passages. | Test on the built files |
| E9 | Section 13 keeps its page. The sitemap gains one address, 134 to 135, and loses none. No two pages share a title. | Test |
| E10 | Every label opens its own words by mouse and keyboard. Nothing scrolls sideways from 320 to 1280 pixels. The main text appears within 2.5 seconds on a simulated slow phone, and the layout shift is at most 0.05. | Browser checks and speed check on the built pages |
| E11 | "dpbi.gov.in" in K10 is a link to the Board's page on how to complain. The page is read again on the day of release. If it asks for something different, publishing stops and Dilip sees new wording first. | Browser check, and a dated note |
| E12 | Today's 713 tests and 65 browser checks still pass, except those that count four answers, expect Section 13 for a complaint, or expect the Act to have no dates. Each changed test is listed. | Full run |
| E13 | A reviewer who did not build it gives Ship on code and Pass on security. The legal checker confirms the dates and new sentences against the Gazette notification. | Review records |

### Searches for E6

| Typed | First result |
|---|---|
| Where do I complain? | the new answer |
| Where do I complain about how a company handles my data? | the new answer |
| how do I complain | the new answer |
| complain to the board | the new answer |
| company did not reply to my complaint | the new answer |
| grievance officer | the new answer |
| shikayat kahan kare | the new answer |
| false complaint | the new answer |
| complaint against consent manager | the new answer |
| complaint to delete my data | the new answer |
| withdraw my complaint | the new answer |
| complain about access | the new answer |
| section 13 | Section 13 |
| section 12 complaint | Section 12, as today |
| complaint about a leak | the breach answer, as today |
| data protection board | Section 18, as today |
| appeal | Section 29, as today |
| can I get compensation | the breach answer, as today |

## Known costs

- "Report a company" and "company not replying" open Section 11, as they do today. "Mediation" and "ninety days" find nothing, as today.
- "Police complaint" opens the new answer. It opens Section 13 today. The page is about data complaints only.
- The date notes on the four live answers get longer, because they name each section.
- Those notes say "Section 6" and "Section 27" apply from 13 May 2027. That is true of the parts those answers use. One part of each starts earlier, and the section's own page says so.
- The passages at the foot of an answer print Section 27(1) whole beside "Applies from 13 May 2027". That is right for the clauses the answers cite. Clause (d), on Consent Managers' registration, started on 13 November 2026, as Section 27's own page says. The review found this after the build.

## After the build

Dilip is asked before a preview goes online, before a pull request opens and before anything is published.
