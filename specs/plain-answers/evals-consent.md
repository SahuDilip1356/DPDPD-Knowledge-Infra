# Checks for the consent answer page

Approved by Dilip on 28 December 2026 ("Approve, build"), before the build. The page is `/questions/take-back-consent`, with the 24 lines he approved on 28 December 2026. Risk: high, because these are legal statements under SaralPrivacy's name.

| # | It passes only if | How it is checked |
|---|---|---|
| E1 | The page shows exactly the 24 approved lines, in order. One changed word stops the live build. | Test, and a real build with one word changed |
| E2 | The breach and deletion answers keep their words and approvals. | Fingerprints, and page text before and after |
| E3 | Every quote is in the law file, every passage is shown whole, and no sentence shows the same label twice. | Citation check and tests |
| E4 | The date notes are right the day before and the day after 13 May 2027. A wrong law date stops the build. | Test, and a real build with a wrong date |
| E5 | The front page question opens the new answer. The other five questions and the breach sample stay the same. | Test and browser check |
| E6 | Every search in the table below gives the result shown first. All earlier search tests still pass, except the four that expect Section 6 for taking back consent. | Test |
| E7 | An answer still appears in search only for its own words, never for its title alone. | The existing rule test, now covering three answers |
| E8 | The front page downloads no text from the new answer or its law passages. | Test on the built files |
| E9 | Section 6 keeps its page. The sitemap gains one address, 132 to 133, and loses none. No two pages share a title. | Test |
| E10 | Every label opens its own words by mouse and keyboard. Nothing scrolls sideways from 320 to 1280 pixels. The main text appears within 2.5 seconds on a simulated slow phone, and the layout shift is at most 0.05. | Browser checks and speed check on the built pages |
| E11 | Today's 569 tests and 44 browser checks still pass, except those that count two answers or expect Section 6 for this question. | Full run |
| E12 | A reviewer who did not build it gives Ship on code and Pass on security. | Review records |

## Searches for E6

| Typed | First result |
|---|---|
| Can I take back my consent? | the new answer |
| withdraw my consent | the new answer |
| take back consent | the new answer |
| revoke consent | the new answer |
| remove consent | the new answer |
| cancel my consent | the new answer |
| consent wapas | the new answer |
| unsubscribe | the new answer |
| stop using my data | the new answer |
| consent | Section 6 |
| section 6 | Section 6 |
| app is using my data without consent | Section 6 |
| consent manager | the glossary's "Consent Manager" |
| delete my data | the deletion answer |
| remove my number | the deletion answer |
| cancel my account | the deletion answer |
| my data was leaked | the breach answer |
| withdraw complaint | Section 13 |
| take a complaint to the board | Section 13 |
| small shop | the page for organisations |

## Fixed order for search

Dilip chose this on 28 December 2026, after the same kind of search fault survived two fixes. A breach comes first, then a complaint, deleting, and consent. Words such as "cancel" and "stop" decide only when none of those is typed. A named section or Rule, or a full title, still comes before all of them.

## Known costs

- "Get my data back" opens the new answer, because it holds the word "back".
- "Cancel order" and "cancel penalty" open the deletion answer.
- "Can I withdraw consent and get my money back" opens the breach answer first, then the new one.
- "Can a company take my data" opened Section 35 in the trial. As built, it opens Section 11.

## After the build

Dilip is asked before a preview goes online, before a pull request opens and before anything is published.

## Approved wording

Dilip approved C1 to C24 on 28 December 2026 ("I approve all wording").

### The short answer

**C1.** Yes, at any time, if the organisation uses your data because you agreed to it. Unless an exemption applies, taking your consent back must be about as easy as giving it was.

<sub>Source: Section 6(4), Section 17(1)</sub>

**C2.** The organisation must then stop using your data within a reasonable time, and must delete it, unless one of the exceptions below applies.

<sub>Source: Section 6(6), Section 8(7)(a)</sub>

**C3.** Deletion may not be immediate. The Rules make organisations keep personal data for at least one year after each use of it, even if you delete your account.

<sub>Source: Rule 8(3)</sub>

*Date note (fills itself in):* When this applies. The two Rules behind this answer, Rule 8 and Rule 14, apply from 13 May 2027. On (today’s date) they are not in force yet. We have not yet confirmed when the sections of the Act start.

### How to take it back

**C4.** **Look at what you were shown when you agreed.** Unless an exemption applies, the notice you get with a request for consent must tell you how to take your consent back. The request must also give a contact for using your rights.

<sub>Source: Section 5(1), Section 6(3), Section 17(1)</sub>

**C5.** **Or look on its website or app.** It must show how to make a request, and any details it needs to identify you.

<sub>Source: Rule 14(1)(a), Rule 14(1)(b)</sub>

**C6.** We found nothing in the Act or the Rules that says you must give a reason.

<sub>Our own reading, no source label</sub>

**C7.** A parent or lawful guardian can do this for a child under 18. If a person with a disability has a lawful guardian, the guardian can also do it for them.

<sub>Source: Section 2(f), Section 2(j)</sub>

**C8.** **You may also be able to use a Consent Manager.** This is a service registered with the Data Protection Board of India. It lets you give, manage, review and take back consent in one place. We have not checked whether any is registered yet, or which organisations work with one.

<sub>Source: Section 6(7), Section 2(g)</sub>

**C9.** **You can also take back consent you gave before the Act starts.** The organisation can keep using that data until you do. Once the Act starts, it must give you a notice saying how, as soon as reasonably practicable, unless an exemption applies.

<sub>Source: Section 5(2)(a), Section 17(1), Section 5(2)</sub>

**C10.** **If you gave your data yourself, without being asked for consent,** you can still say you no longer agree. The Act’s example is a broker you message for help finding a home to rent. Once you say you no longer need help, the broker must stop using your data.

<sub>Source: Section 7(a)</sub>

### What happens next

**C11.** **The organisation must stop using your data.** It must also make any company that processes the data on its behalf stop. The Act says “within a reasonable time” and gives no number of days. This does not apply where a law requires or allows the use without your consent, or an exemption applies.

<sub>Source: Section 6(6), Section 17(1)</sub>

**C12.** **Others may still have your data.** This duty does not mention organisations it shared your data with for their own use. Unless an exemption applies, you can ask who they are.

<sub>Source: Section 6(6), Section 11(1), Section 17(1)</sub>

**C13.** **It must delete your data.** Any company that processes it on its behalf must delete it as well. This does not apply where a law requires the data to be kept, or an exemption applies.

<sub>Source: Section 8(7)(a), Section 8(7)(b), Section 8(7), Section 17(1)</sub>

**C14.** **You may lose the service.** The Act’s example is a shopping app. It may stop you placing new orders, but it cannot stop handling your data for an order you have already paid for.

<sub>Source: Section 6(5)</sub>

**C15.** **It does not change the past.** Taking back consent does not make earlier use of your data unlawful, if that use was based on your consent.

<sub>Source: Section 6(5)</sub>

### When it can keep or use your data anyway

**C16.** **It must keep your data for at least one year.** The year runs from each time the data is processed, and covers the logs too. It is kept for government purposes the Rules list, such as national security or work done under a law, not so the organisation can carry on as before. After that the organisation must delete the data and logs, unless another law or the Government requires longer, or an exemption applies.

<sub>Source: Rule 8(3), Seventh Schedule, Section 6(6)</sub>

**C17.** **When another law requires it.** The Act’s example is a bank that must by law keep records of its clients’ identity for ten years after an account is closed.

<sub>Source: Section 8(7)</sub>

**C18.** **When the law allows use without your consent.** Examples are some uses for employment or in a medical emergency, and work the State does under a law.

<sub>Source: Section 6(6), Section 7(f), Section 7(i), Section 7(c)</sub>

**C19.** **When it is a government body.** It must still stop using your data, unless the law allows the use without your consent or an exemption applies. But the duty to delete when you take back consent does not apply to processing by the State or its bodies.

<sub>Source: Section 6(6), Section 17(4)</sub>

**C20.** **When another exemption applies.** Examples are data needed to enforce a legal right or claim, and data processed to investigate an offence.

<sub>Source: Section 17(1)(a), Section 17(1)(c)</sub>

**C21.** **When you made it public.** This law does not cover personal data that you have made public yourself, such as on social media. Only what you made public is left out, not everything the platform holds about you.

<sub>Source: Section 3(c)</sub>

### If it refuses or does not reply

*Date note (fills itself in):* We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027.

**C22.** **Complain to the organisation first.** Unless an exemption applies, you have a right to a complaints process, and you must use it before going to the Board.

<sub>Source: Section 13(1), Section 13(3)</sub>

**C23.** It must respond within the period it publishes, which can be no more than ninety days.

<sub>Source: Section 13(2), Rule 14(3)</sub>

**C24.** **Then complain to the Data Protection Board of India.** It first decides whether there are enough grounds for an inquiry.

<sub>Source: Section 27(1)(b), Section 28(3)</sub>

## The words of law behind each line

| Line | Source | Exact words |
|---|---|---|
| C1 | Section 6(4) | “the right to withdraw her consent at any time, with the ease of doing so being comparable to the ease with which such consent was given” |
| C1 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C2 | Section 6(6) | “within a reasonable time, cease and cause its Data Processors to cease processing the personal data” |
| C2 | Section 8(7)(a) | “erase personal data, upon the Data Principal withdrawing her consent” |
| C3 | Rule 8(3) | “for a minimum period of one year from the date of such processing” |
| C4 | Section 5(1) | “the manner in which she may exercise her rights under sub-section (4) of section 6” |
| C4 | Section 6(3) | “providing the contact details of a Data Protection Officer, where applicable, or of any other person authorised” |
| C4 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C5 | Rule 14(1)(a) | “the details of the means using which a Data Principal may make a request” |
| C5 | Rule 14(1)(b) | “which may be required to identify her under its terms of service” |
| C6 | none | our reading: no provision asks for one |
| C7 | Section 2(f) | “an individual who has not completed the age of eighteen years” |
| C7 | Section 2(j) | “a child, includes the parents or lawful guardian of such a child; (ii) a person with disability, includes her lawful guardian, acting on her behalf” |
| C8 | Section 6(7) | “may give, manage, review or withdraw her consent to the Data Fiduciary through a Consent Manager” |
| C8 | Section 2(g) | “a person registered with the Board, who acts as a single point of contact” |
| C9 | Section 5(2)(a) | “shall, as soon as it is reasonably practicable, give to the Data Principal a notice” |
| C9 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C9 | Section 5(2) | “may continue to process the personal data until and unless the Data Principal withdraws her consent” |
| C10 | Section 7(a) | “Subsequently, X informs Y that X no longer needs help from Y . Y shall cease to process the personal data of X” |
| C11 | Section 6(6) | “within a reasonable time, cease and cause its Data Processors to cease processing the personal data of such Data Principal unless such processing without her consent is required or authorised” |
| C11 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C12 | Section 6(6) | “cease and cause its Data Processors to cease processing” |
| C12 | Section 11(1) | “the identities of all other Data Fiduciaries and Data Processors with whom the personal data has been shared” |
| C12 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C13 | Section 8(7)(a) | “erase personal data, upon the Data Principal withdrawing her consent” |
| C13 | Section 8(7)(b) | “cause its Data Processor to erase any personal data” |
| C13 | Section 8(7) | “unless retention is necessary for compliance with any law for the time being in force” |
| C13 | Section 17(1) | “The provisions of Chapter II, except sub-sections (1) and (5) of section 8” |
| C14 | Section 6(5) | “may stop enabling X to use the app or website for placing orders, but may not stop the processing for supply of the goods already ordered and paid for” |
| C15 | Section 6(5) | “such withdrawal shall not affect the legality of processing of the personal data based on consent before its withdrawal” |
| C16 | Rule 8(3) | “for a minimum period of one year from the date of such processing, for the purposes as specified in the Seventh Schedule, after which the Data Fiduciary shall cause such personal data and logs to be erased” |
| C16 | Seventh Schedule | “Use, by the State or any of its instrumentalities, of personal data of a Data Principal in the interest of sovereignty and integrity of India or security of the State” |
| C16 | Section 6(6) | “within a reasonable time, cease and cause its Data Processors to cease processing the personal data” |
| C17 | Section 8(7) | “Since retention is necessary for compliance with law, Y shall retain X’s personal data for the said period” |
| C18 | Section 6(6) | “unless such processing without her consent is required or authorised” |
| C18 | Section 7(f) | “for responding to a medical emergency” |
| C18 | Section 7(i) | “for the purposes of employment” |
| C18 | Section 7(c) | “for the performance by the State or any of its instrumentalities of any function under any law” |
| C19 | Section 6(6) | “within a reasonable time, cease and cause its Data Processors to cease processing the personal data of such Data Principal unless such processing without her consent is required or authorised” |
| C19 | Section 17(4) | “In respect of processing by the State or any instrumentality of the State, the provisions of sub-section (7) of section 8 and sub-section (3) of section 12” |
| C20 | Section 17(1)(a) | “is necessary for enforcing any legal right or claim” |
| C20 | Section 17(1)(c) | “prevention, detection, investigation or prosecution of any offence” |
| C21 | Section 3(c) | “personal data that is made or caused to be made publicly available by— (A) the Data Principal to whom such personal data relates” |
| C22 | Section 13(1) | “the right to have readily available means of grievance redressal” |
| C22 | Section 13(3) | “shall exhaust the opportunity of redressing her grievance under this section before approaching the Board” |
| C23 | Section 13(2) | “shall respond to any grievances” |
| C23 | Rule 14(3) | “within a reasonable period not exceeding ninety days” |
| C24 | Section 27(1)(b) | “a breach in observance by a Data Fiduciary of its obligations in relation to her personal data or the exercise of her rights” |
| C24 | Section 28(3) | “whether there are sufficient grounds to proceed with an inquiry” |

## Not checked

- When the sections of the Act start.
- Whether any Consent Manager is registered yet.
- Our copy of the law against the Gazette, in this round.

## Longer quotes, 29 December 2026

The quotes from Sections 17(1) (Chapter II), 17(4) and 3(c) above were lengthened so that a phone shows the words "shall not apply where—", "shall not apply" or "not apply to". The sentences did not change. Dilip approved this on 29 December 2026; see evals-see.md.
