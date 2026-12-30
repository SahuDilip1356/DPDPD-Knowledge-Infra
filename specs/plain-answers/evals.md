# Evals: plain answers for the public

**Status:** E1 to E12 approved (Dilip, "Approve, build", 2026-12-27). The wording is approved (Dilip, "I approve all wording", 2026-12-27).
Each is pass or fail. Commands run from `deployments/dpdpa-wiki`.

| ID | Checks | Pass when | How |
|---|---|---|---|
| E1 | AC1 | With no script: one h1, six questions, one "Answered in plain words", five naming their section, and the four parts below them; the sample equals the approved answer's words. In a browser at 1280×800 and 375×812 the search box is on the first screen | `tests/home.test.js` on the built page; screenshots |
| E2 | AC2 | Every situation line, journey, course item, common question and the form's notice on today's front page is on `/for-organisations`, word for word; the three old link forms open the right part | `tests/organisations.test.js` against `tests/baselines/front-page.json`; `tests/browser/plain-answers.sh e2` |
| E3 | AC3 | With no script: five sections, every cited passage in full, "not legal advice", and that other laws are not covered | `tests/question.test.js` |
| E4 | AC4 | Click, tap, Enter and Space each show the right passage with the phrase marked; Escape and Close return focus; checked at 1280 and 375 | `tests/browser/plain-answers.sh e4`, evidence in `.sd/qa/` |
| E5 | AC5 | Planted records with an unknown provision, unit and clause, and with one changed letter, each stop the build with the named reason; so does an out-of-date passages file; no passage contains "CHAPTER" | `tests/answer-passages.test.js` |
| E6 | AC6 | With `VERCEL_ENV` unset or `production`, an unapproved record, one changed word and one changed status template each fail; with `preview` the page builds, shows "Draft wording" and has exactly one robots tag, `noindex`. The pull request job fails on a draft. Dilip has marked every row of both wording tables | `tests/approval.test.js`, `tests/question.test.js`; this file |
| E7 | AC7 | At 23:59 India time on 12 May 2027 "not in force"; at 00:01 on 13 May "in force"; made-up Act dates, some and all, give S4 and S6; the built page names its build day; no built page has a number followed by "day" or "days" in the dates band or a status line | `tests/dates.test.js`, `tests/answers.test.js`; search of the built site |
| E8 | AC8 | First result is as listed below for all ten searches | `tests/search.test.js` |
| E9 | AC9 | Empty and unmatched searches say what to do; 5,000 characters answer within 100 ms; `<img src=x onerror=alert(1)>` shows as text; no request carries the typed words and the address does not change; the search list is its own file, 30 KB or less compressed | `tests/search.test.js`, `tests/bundle-budget.test.js`; `tests/browser/plain-answers.sh e9` |
| E10 | AC10 | The menu has exactly the six items; every internal link in the built site opens a built page | `tests/navigation.test.js` |
| E11 | AC11 | Every address in `tests/baselines/sitemap.txt` is still there, plus the two new ones; titles are unique; the common questions' data is on `/for-organisations` only | `tests/smoke.test.js` |
| E12 | AC12 | At 375, 768, 1280 and 200% zoom: no sideways scroll, 44 px controls, contrast 4.5:1 or more, all controls named in VoiceOver; LCP 2.5 s or less, CLS 0.05 or less, blocking time 200 ms or less | design gate, browser check, VoiceOver |

## Searches for E8

| Typed | First result |
|---|---|
| my data was leaked | breach answer |
| my bank says my data leaked | breach answer |
| mera data leak ho gaya | breach answer |
| will I get compensation | breach answer |
| 72 hours | breach answer |
| section 6 | Section 6 |
| delete my data | the deletion answer (Section 12 until AC13) |
| withdraw consent | the consent answer (Section 6 until AC14) |
| child data | Section 9 |
| is this law applicable now | What applies when |

The organisations page shows only when every word typed is a business word ("small shop", "website owner"). "Shop took my photo" does not show it. Hindi words count too, so "shop ने मेरा नंबर ले लिया" does not show it either. Dilip chose this rule on 27 Dec 2026 ("Yes, switch it"). `tests/search.test.js` holds the public and business searches that prove it.

## Breach wording for Dilip's legal check (E6)

The gazette words are checked by the build. This table is for the meaning. Mark each row ok or
write the change.

| # | Our words | Rests on | Look for | Dilip |
|---|---|---|---|---|
| W1 | If a breach affects you, the organisation responsible for your data must tell you and the Data Protection Board of India, unless an exemption applies. Exemptions cover, for example, some work of courts and the investigation of offences. | S8(6), S17(1)(b), S17(1)(c) | corrected 27 Dec 2026 (Dilip, "Yes, use them"); "organisation responsible" for Data Fiduciary | approved 2026-12-27 |
| W2 | Once it knows of the breach, it must tell you without delay, in clear and plain words. | R7(1) | corrected 27 Dec 2026 (Dilip, "Push with both") | approved 2026-12-27 |
| W3 | To the best of its knowledge, the organisation must tell you: what happened, how far it went and when; what it is likely to mean for you; what it is doing, if anything, to reduce the risk; what you can do to protect yourself; whom to contact with questions. | R7(1)(a) to (e) | nothing dropped | approved 2026-12-27 |
| W4 | It must be sent to you through your account with them, or through a contact you registered with them. | R7(1) | corrected 27 Dec 2026 (Dilip, "Yes, all three") | approved 2026-12-27 |
| W5 | Unless an exemption applies, you have a right to a complaints process, and you must use it before going to the Board. | S13(1), S13(3); the exemption is S17(1), cited at W1 | corrected 27 Dec 2026 (Dilip, "Yes, all three") | approved 2026-12-27 |
| W6 | It must respond within the period it publishes, which can be no more than ninety days. | S13(2), R14(3) | the Rule's own wording is awkward | approved 2026-12-27 |
| W7 | The Board first decides whether there are enough grounds for an inquiry. | S27(1)(b), S28(3) | | approved 2026-12-27 |
| W8 | After an inquiry, it can impose a penalty if it finds the breach of the law significant. It must give the organisation a chance to be heard first. | S33(1) | corrected 27 Dec 2026 (Dilip, "Yes, use them") | approved 2026-12-27 |
| W9 | The Board can warn you or make you pay costs if it finds a complaint false or frivolous. | S28(12) | tone: a warning, not a deterrent | approved 2026-12-27 |
| W10 | Penalties go to the Consolidated Fund of India, which is the government's account. | S34 | | approved 2026-12-27 |
| W11 | We found nothing in the Act or the Rules that sets out a payment to the people affected. Other laws are not covered here. | our reading; no provision says it | whether to keep it | approved 2026-12-27 |
| W12 | Any unauthorised processing of personal data counts. So does accidental disclosure, acquisition, sharing, use, alteration or destruction, or accidental loss of access. In each case it must compromise the data's confidentiality, integrity or availability. | S2(u) | | approved 2026-12-27 |
| W13 | The organisation must describe the breach to the Board without delay, then send fuller details within seventy-two hours of becoming aware of it. The Board can allow longer if the organisation asks in writing. | R7(2) | | approved 2026-12-27 |
| W14 | It is wider than hacking. | our summary of S2(u) | | approved 2026-12-27 |
| W15 | The law calls the organisation responsible a "Data Fiduciary": whoever decides, alone or with others, why and how your data is processed. | S2(i) | | approved 2026-12-27 |
| W16 | You are the "Data Principal": the person the data is about. For a child, this includes the parents or lawful guardian. For a person with a disability, it includes a lawful guardian acting for them. | S2(j) | corrected 27 Dec 2026 (Dilip, "Yes, use them") | approved 2026-12-27 |
| W17 | Is there a 72-hour deadline? Yes, but it is for telling the Board, not for telling you. | R7(2)(b) | corrected 27 Dec 2026 (Dilip, "Yes, all three") | approved 2026-12-27 |
| W18 | Complain to the organisation first. Then complain to the Board. | S13(3), S27(1)(b) | | approved 2026-12-27 |
| W19 | Keep your complaint accurate. | our advice, from S28(12) | whether to keep it | approved 2026-12-27 |
| W20 | Don't expect the penalty to come to you. | our summary of S34 | | approved 2026-12-27 |
| W21 | The law says "she" and "her" for everyone. | S2(y) | | approved 2026-12-27 |
| W22 | This answer covers only the Digital Personal Data Protection Act, 2023 and its Rules. It is not legal advice. | | | approved 2026-12-27 |

| W23 | (13 Nov 2025: Rules 1, 2 and 17 to 21) How the Board is set up and how it works. | front page, "What applies when" | Rules 1 and 2 are the title and the definitions | approved 2026-12-27 |
| W24 | (13 Nov 2026: Rule 4) Registration and duties of Consent Managers. | same | | approved 2026-12-27 |
| W25 | (13 May 2027: the other Rules) The rest, including notices, breaches, children’s data and your rights. | same | | approved 2026-12-27 |

### Changes proposed by the code review, 27 December 2026 (both accepted by Dilip, "Push with both")

| Line | Now | Proposed | Why |
|---|---|---|---|
| W2 | It must do this without delay, in clear and plain words. | Once it knows of the breach, it must tell you without delay, in clear and plain words. | "This" also covers telling the Board, and Rule 7(1) sets "clear and plain" for the person only. It also starts when the organisation becomes aware |
| W4 | It should reach you through your account with them, or through a contact you registered with them. | It must reach you through your account with them, or through a contact you registered with them. | The Rule says "shall" |

### Changes proposed by the Codex review, 27 December 2026 (all accepted by Dilip, "Yes, use them")

| Line | Before | Why |
|---|---|---|
| W1 | If a breach affects you, the organisation responsible for your data must tell you. It must also tell the Data Protection Board of India. | Section 17(1) switches this duty off in some cases |
| W8 | It must hear the organisation first. | Section 33(1) requires the opportunity, whether or not it is used |
| W16 | You are the "Data Principal": the person the data is about. | Section 2(j) includes parents and guardians |

### Changes after the review of 27 December 2026 (all accepted by Dilip, "Yes, all three")

| Line | Before | Why |
|---|---|---|
| W5 | You have a right to a complaints process, and you must use it before going to the Board. | Section 17(1) also switches off Chapter III, which holds Section 13 |
| W4 | It must reach you through your account with them, or through a contact you registered with them. | "Reach you" can sound like a promise that it arrives |
| W17 | Yes, but it is for the Board, not for you. | It is the organisation's deadline, not the Board's |

Still open: W9 and W19 may put a reader off complaining (first-time reader).

W1 to W22 and the status lines are in the answer's fingerprint. So is the lead-in "When this applies." W23 to W25 are on the front page and are not.

Dilip approved W1 to W25 and S1 to S10 on 2026-12-27 ("I approve all wording"), after reading the whole answer. The fingerprint is in the answer record.

## Status lines the page fills in by date

`{day}` is the reader's day, or the day the page was made when scripting is off.

| # | Shown when | Words | Dilip |
|---|---|---|---|
| S1 | before 13 May 2027 | When this applies. The two Rules behind this answer, Rule 7 and Rule 14, apply from 13 May 2027. On {day} they are not in force yet. | approved 2026-12-27 |
| S2 | from 13 May 2027 | When this applies. The two Rules behind this answer, Rule 7 and Rule 14, have been in force since 13 May 2027. | approved 2026-12-27 |
| S3 | a cited section of the Act has no date | We have not yet confirmed when the sections of the Act start. | approved 2026-12-27 |
| S4 | some cited sections have a date | Section {n} applies from {date}. (Two or more: "Section {n} and Section {n} apply from {date}." Already started: "has applied since", "have applied since".) We have not yet confirmed when the other sections start. | approved 2026-12-27 |
| S4a | every cited section has a date | The first sentence of S4, alone | approved 2026-12-27 |
| S5 | beside "What you can do", while any of its sections has no date | We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027. (From that day: "has applied since".) | approved 2026-12-27 |
| S6 | all dates known, some still ahead | You cannot use these steps yet. {each provision still ahead} applies from {date}. | approved 2026-12-29 (was "all of these steps", approved 2026-12-27) |
| S7 | everything in force | (no note) | approved 2026-12-27 |
| S8 | beside a passage of law whose start date is ahead | Applies from {date}. | approved 2026-12-27 |
| S9 | beside a passage of law already in force | In force since {date}. | approved 2026-12-27 |
| S10 | beside a passage of law with no confirmed date | Start date still being checked. | approved 2026-12-27 |

S8 to S10 were already on the page. The second review found they were missing from this table and from the fingerprint, so both now cover them. Their words have not changed.

S1 differs from the mockup in one way: it names the day, so the page stays true if nobody rebuilds it.
