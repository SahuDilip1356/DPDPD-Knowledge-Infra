# Checks for the page on seeing your data

Approved by Dilip on 28 December 2026 ("Approve, build"), before the build. The page is `/questions/see-my-data`, with the wording he approved on 28 December 2026: 24 lines, the title, and one corrected sentence (L1) on the deletion and consent pages. Risk: high, because these are legal statements under SaralPrivacy's name.

| # | It passes only if | How it is checked |
|---|---|---|
| E1 | The page shows exactly the 24 approved lines, in order. One changed word stops the live build. | Test, and a real build with one word changed |
| E2 | The deletion and consent pages change by the L1 sentence and nothing else. The breach answer does not change. | Fingerprints, and page text before and after |
| E3 | Every quote is in the law file, every passage is shown whole, and no sentence shows the same label twice. | Citation check and tests |
| E4 | The date notes name Rules 14 and 23 and are right the day before and the day after 13 May 2027. A wrong law date stops the build. | Test, and a real build with a wrong date |
| E5 | The front page asks "Can I see the data a company has about me?" and opens the new answer. The other five questions and the breach sample stay the same. | Test and browser check |
| E6 | Every search in the table below gives the result shown first. All earlier search tests still pass, except those listed under it. | Test |
| E7 | In search, the new answer comes last. It appears only when every main word typed is one of its own words, and never when "act", "law", "rule" or "section" is typed. | Test, with each of its words beside other subjects |
| E8 | The front page downloads no text from the new answer or its law passages. | Test on the built files |
| E9 | Section 11 keeps its page. The sitemap gains one address, 133 to 134, and loses none. No two pages share a title. | Test |
| E10 | Every label opens its own words by mouse and keyboard. Nothing scrolls sideways from 320 to 1280 pixels. The main text appears within 2.5 seconds on a simulated slow phone, and the layout shift is at most 0.05. | Browser checks and speed check on the built pages |
| E11 | Today's 651 tests and 54 browser checks still pass, except those that count three answers, hold the old fingerprints, or expect Section 11 for these searches. | Full run |
| E12 | A reviewer who did not build it gives Ship on code and Pass on security. | Review records |

## Searches for E6

| Typed | First result |
|---|---|
| Can I see the data a company has about me? | the new answer |
| What can I ask a company about my data? | the new answer |
| see my data | the new answer |
| show me my data | the new answer |
| what data does the company have | the new answer |
| which company has my data | the new answer |
| who did they share my data with | the new answer |
| copy of my data | the new answer |
| access my data | the new answer |
| data dikhao | the new answer |
| section 11 | Section 11 |
| copy of the act | not the new answer |
| shop took a copy of my aadhaar | Section 5, as today |
| access without permission | Section 6, as today |
| see my child's data | Section 9, as today |
| show penalty | Section 33, as today |
| complain about access | Section 13, as today |
| revoke access | the consent answer |
| stop sharing my data | the consent answer |
| ask a company to delete my data | the deletion answer |
| how do I see if my data was leaked | the breach answer |

Nine earlier tests expect Section 11 and will expect the new answer: "What can I ask a company about my data?", "copy of my account data", "copy of my phone number", "can a company take my data", "what data does the company have", "what does the company know about me", "which company has my data", "company" and "who can I ask". A tenth tries "copy of my" with a list of things. "Account" and "phone number" move to the new answer, and the rest, such as "photos", stay on Section 11.

## How search changes

The new answer gets last place in the fixed order, after a breach, a complaint, deleting and consent. In a trial, giving "copy" and "access" the same pull as "delete" sent "shop took a copy of my aadhaar" to the wrong page. So its words count only when nothing else is typed. This is the rule Dilip already chose for the organisations page. Across 414 trial searches, no search about another subject moved except those with "act" or "law", which E7 rules out. The review later found one more kind, listed under known costs.

## Known costs

- "Who has my data" opens the breach answer, as it does today.
- "Copy of my photos" and "aadhaar copy" open Section 11, as they do today.
- "Download my data" finds nothing, as it does today.
- "Do I have to share my phone number" opens the new answer. It opened Section 5 before. "Share", "phone" and "number" are all allowed words, so E7 lets it through. The review found this after the build.

## After the build

Dilip is asked before a preview goes online, before a pull request opens and before anything is published.

## Approved wording

Dilip approved V1 to V24, the title and L1 on 28 December 2026 ("I approve all wording").

### The short answer

**V1.** Yes, if you gave the company consent, or chose to give it your data for a purpose and did not object to its use. You can ask for a summary of your data, what it does with that data, and who it has shared it with, unless an exemption applies.

<sub>Source: Section 11(1), Section 7(a), Section 11(1)(a), Section 11(1)(b), Section 17(1)</sub>

**V2.** The Act gives you a summary. It does not promise a copy of everything the company holds.

<sub>Source: Section 11(1)(a)</sub>

**V3.** The Act and the Rules set no number of days for answering this request. The ninety-day limit is for answering complaints.

<sub>Source: Rule 14(3)</sub>

*Date note (fills itself in):* When this applies. The two Rules behind this answer, Rule 14 and Rule 23, apply from 13 May 2027. On (today’s date) they are not in force yet. We have not yet confirmed when the sections of the Act start.

### What you can ask for

**V4.** **A summary of your data.** It covers the personal data the organisation is processing, and what it does with that data.

<sub>Source: Section 11(1)(a)</sub>

**V5.** **Who else has it.** The organisation must name the others it shared your data with, and describe what it shared. That includes companies that process the data on its behalf. The exceptions are below.

<sub>Source: Section 11(1)(b)</sub>

**V6.** **Nothing more so far.** The Act lets the Rules add to this list. We found nothing added in the Rules.

<sub>Source: Section 11(1)(c)</sub>

**V7.** **If you want a full copy,** you can still ask for one, but we found nothing in the Act or the Rules that makes the organisation give it. Another law may. This Act works alongside other laws.

<sub>Source: Section 38(1)</sub>

### How to ask

**V8.** **Look on its website or app.** It must show how to make a request, and any details it needs to identify you. Ask in that way, and give those details.

<sub>Source: Rule 14(1)(a), Rule 14(1)(b), Rule 14(2)</sub>

**V9.** **If you cannot find how to ask,** use the contact you were given when you agreed. Unless an exemption applies, a request for consent must give one. The organisation may still ask you to use the method it has published.

<sub>Source: Section 6(3), Section 17(1), Rule 14(2)</sub>

**V10.** **You can ask even after taking back your consent.** The right covers an organisation you gave consent to before, for data it is still processing. Storing data counts as processing it.

<sub>Source: Section 11(1), Section 11(1)(a), Section 2(x)</sub>

**V11.** We found nothing in the Act or the Rules that says you must give a reason, or that says whether an organisation can charge a fee.

<sub>Our own reading, no source label</sub>

**V12.** A parent or lawful guardian can do this for a child under 18. If a person with a disability has a lawful guardian, the guardian can also do it for them.

<sub>Source: Section 2(f), Section 2(j)</sub>

**V13.** **If something in the summary is wrong,** you can ask the organisation to correct it, complete it or update it, unless an exemption applies. You can also ask it to delete your data, with some limits.

<sub>Source: Section 12(1), Section 17(1), Section 12(3)</sub>

### When you may not get an answer, or a full one

**V14.** **When it only ever used your data on another ground.** This right is against organisations you gave consent to, or chose to give your data to. The Act does not give it against others. Examples of other grounds are some uses for employment or in a medical emergency, and work the State does under a law.

<sub>Source: Section 11(1), Section 7(a), Section 7(f), Section 7(i), Section 7(c)</sub>

**V15.** **You can still ask it questions.** Unless an exemption applies, every organisation must publish a contact who can answer your questions about how it processes your data.

<sub>Source: Section 8(9), Section 17(1)</sub>

**V16.** **When it shared your data for a criminal or cyber investigation.** The organisation does not have to name the body it shared with, or describe what it shared, if the law allows that body to get your data. The body must have asked in writing, to prevent, detect or investigate an offence or a cyber incident, or to prosecute or punish an offence.

<sub>Source: Section 11(2)</sub>

**V17.** **When the Government tells it not to say.** The Government can require an organisation not to tell you that it gave the Government information. It can do this where telling you is likely to harm the sovereignty and integrity of India or the security of the State.

<sub>Source: Rule 23(2)</sub>

**V18.** **When the Government has excused it.** The Government can free some organisations from this duty, including startups. We have not checked whether it has done so for any.

<sub>Source: Section 17(3), Section 17(5)</sub>

**V19.** **When another exemption applies.** Examples are data needed to enforce a legal right or claim, data processed to investigate an offence, and checks on the finances of someone who has defaulted on a loan from a bank or other financial institution, if the checks follow other laws on disclosing information. The Act also does not apply to data processed by State bodies that the Government names in the interests of national security, public order or similar grounds.

<sub>Source: Section 17(1)(a), Section 17(1)(c), Section 17(1)(f), Section 17(2)(a)</sub>

**V20.** **When your data is only on paper.** This law covers data collected in digital form, or collected in another form, such as on paper, and digitised later.

<sub>Source: Section 3(a)</sub>

**V21.** **When you made it public, or someone else did because a law requires it.** This law does not cover personal data that you made public yourself, such as on social media, or that someone else has made public because a law requires it. Other data the organisation holds about you is not left out for this reason.

<sub>Source: Section 3(c)</sub>

### If it refuses or does not reply

*Date note (fills itself in):* We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027.

**V22.** **Complain to the organisation first.** Unless an exemption applies, you have a right to a complaints process, and you must use it before going to the Board.

<sub>Source: Section 13(1), Section 13(3)</sub>

**V23.** It must respond within the period it publishes, which can be no more than ninety days.

<sub>Source: Section 13(2), Rule 14(3)</sub>

**V24.** **Then complain to the Data Protection Board of India.** It first decides whether there are enough grounds for an inquiry.

<sub>Source: Section 27(1)(b), Section 28(3)</sub>

### L1: one sentence to correct on two live pages

The deletion and consent pages both end their line on public data with: "Only what you made public is left out, not everything the platform holds about you."

That is slightly too strong. Section 3(c) also leaves out data that someone else must make public by law.

**L1.** Replace that sentence on both pages with: "Other data the platform holds about you is not left out for this reason."

<sub>Source: Section 3(c)</sub>

## Changes after the second-model review

Codex reviewed the page on 29 December 2026 and found three faults. Dilip approved the fixes the same day ("Approve both"). V19 and V21 above carry the new words.

- **V19** left out that the loan must be from a financial institution, and that the checks must follow other laws on disclosing information (Section 17(1)(f)).
- **V21** left out data that must be made public but has not been yet. Section 3(c) leaves it out only once it is public.
- **Quotes.** A phone shows only the quoted words. The Section 11(2) quote had lost "Nothing contained in", so it read as the opposite of the law. Thirteen more, on this page, the deletion page and the consent page, had lost "shall not apply" or "not apply to". Each now quotes more of the Act. No other sentence on the deletion and consent pages changed.

The legal check of those fixes then found that the longer Section 17(1) quote stopped at "shall not apply", just before the "where—" that limits it to six cases. Dilip approved adding "where—" to all 11 quotes with that ending the same day ("Yes, add it"): six on the consent page, four on this page and one on the deletion page.

E2 now allows those longer quotes on the deletion and consent pages, as well as L1.
