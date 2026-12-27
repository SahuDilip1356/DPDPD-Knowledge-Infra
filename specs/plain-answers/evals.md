# Evals: plain answers for the public

**Status:** draft, for Dilip's approval before the build
Each is pass or fail. Commands run from `deployments/dpdpa-wiki`.

| ID | Checks | Pass when | How |
|---|---|---|---|
| E1 | AC1 | With no script: one h1, six questions, one "Answered in plain words", five naming their section. In a browser at 1280×800 and 375×812 the search box is on the first screen | `tests/home.test.js` on the built page; screenshots |
| E2 | AC2 | Every situation line, journey, course item, common question and the form's notice on today's front page is on `/for-organisations`, word for word; the three old link forms open the right part | `tests/organisations.test.js` against a saved copy of today's page; browser check |
| E3 | AC3 | With no script: five sections, every cited passage in full, "not legal advice", and that other laws are not covered | `tests/question.test.js` |
| E4 | AC4 | Click, tap, Enter and Space each show the right passage with the phrase marked; Escape and Close return focus; checked at 1280 and 375 | `tests/question.test.js`; browser check |
| E5 | AC5 | Planted records with an unknown provision, unknown unit and one changed letter each stop the build with the named reason; no passage contains "CHAPTER" | `tests/answers.test.js` |
| E6 | AC6 | A release build fails on an unapproved record and on one changed word; a preview shows "Draft wording" and is not listed. Dilip has marked every row of the wording table below | `tests/answers.test.js`; this file |
| E7 | AC7 | On 12 May 2027 "not in force"; on 13 May 2027 "in force"; with a made-up date for the Act's sections, that date shows and "not confirmed" is gone; "days to go" appears on no page | `tests/answers.test.js`; search of the built site |
| E8 | AC8 | First result is as listed below for all ten searches | `tests/search.test.js` |
| E9 | AC9 | Empty and unmatched searches say what to do; 5,000 characters answer within 100 ms; `<img src=x onerror=alert(1)>` shows as text; no request is sent and the address does not change | `tests/search.test.js`; browser network log |
| E10 | AC10 | The menu has exactly the six items; every internal link in the built site opens a built page | `tests/navigation.test.js` |
| E11 | AC11 | Every address in today's sitemap is still there, plus the two new ones; titles are unique; the common questions' data is on `/for-organisations` only | `tests/smoke.test.js` |
| E12 | AC12 | At 375, 768, 1280 and 200% zoom: no sideways scroll, 44 px controls, contrast 4.5:1 or more, all controls named in VoiceOver; LCP 2.5 s or less, CLS 0.05 or less, INP 200 ms or less | design gate, browser check, VoiceOver |

## Searches for E8

| Typed | First result |
|---|---|
| my data was leaked | breach answer |
| my bank says my data leaked | breach answer |
| mera data leak ho gaya | breach answer |
| will I get compensation | breach answer |
| 72 hours | breach answer |
| section 6 | Section 6 |
| delete my data | Section 12 |
| withdraw consent | Section 6 |
| child data | Section 9 |
| is this law applicable now | What applies when |

## Breach wording for Dilip's legal check (E6)

The gazette words are checked by the build. This table is for the meaning. Mark each row ok or
write the change.

| # | Our words | Rests on | Look for | Dilip |
|---|---|---|---|---|
| W1 | If a breach affects you, the organisation responsible for your data must tell you. It must also tell the Data Protection Board of India. | S8(6) | "organisation responsible" for Data Fiduciary | |
| W2 | It must do this without delay, in clear and plain words. | R7(1) | "clear and plain" is the duty to you; R7(2)(a) sets "without delay" for the Board | |
| W3 | To the best of its knowledge, the organisation must tell you: what happened, how far it went and when; what it is likely to mean for you; what it is doing, if anything, to reduce the risk; what you can do to protect yourself; whom to contact with questions. | R7(1)(a) to (e) | nothing dropped | |
| W4 | It should reach you through your account with them, or through a contact you registered with them. | R7(1) | "should" where the Rule says "shall" | |
| W5 | You have a right to a complaints process, and you must use it before going to the Board. | S13(1), S13(3) | "exhaust" | |
| W6 | It must respond within the period it publishes, which can be no more than ninety days. | S13(2), R14(3) | the Rule's own wording is awkward | |
| W7 | The Board first decides whether there are enough grounds for an inquiry. | S27(1)(b), S28(3) | | |
| W8 | After an inquiry, it can impose a penalty if it finds the breach of the law significant. It must hear the organisation first. | S33(1) | both conditions kept | |
| W9 | The Board can warn you or make you pay costs if it finds a complaint false or frivolous. | S28(12) | tone: a warning, not a deterrent | |
| W10 | Penalties go to the Consolidated Fund of India, which is the government's account. | S34 | | |
| W11 | We found nothing in the Act or the Rules that sets out a payment to the people affected. Other laws are not covered here. | our reading; no provision says it | whether to keep it | |
| W12 | Any unauthorised processing of personal data counts. So does accidental disclosure, acquisition, sharing, use, alteration or destruction, or accidental loss of access. In each case it must compromise the data's confidentiality, integrity or availability. | S2(u) | | |
| W13 | The organisation must describe the breach to the Board without delay, then send fuller details within seventy-two hours of becoming aware of it. The Board can allow longer if the organisation asks in writing. | R7(2) | | |
