# Checks for the deletion answer page

Approved by Dilip on 27 December 2026 ("Approve, build"), before the build. The page is `/questions/delete-my-data`. It uses the same layout as the breach answer, so there is no new design to approve.

Risk: high. The page makes legal statements under SaralPrivacy's name.

| # | Passes when | How it is checked |
|---|---|---|
| E1 | The page shows exactly the 20 lines Dilip approved. If one word changes, the live build stops | fingerprint `365580b4…`, and a test that changes one word |
| E2 | The breach answer does not change: same words, same approval | its fingerprint stays `29de54bc…`, and its page text is compared before and after |
| E3 | Every quoted phrase is in the law file, and every passage of law is shown whole | citation check, and the test that found the cut Section 17(1) |
| E4 | The date notes are right the day before and the day after 13 May 2027, and never print "null". The Seventh Schedule counts under Rule 8. If the two ever have different dates, the build stops | tests with set dates |
| E5 | On the front page, "Can I ask a company to delete my data?" opens the new answer. The other five questions and the sample stay as they are | test on the built page |
| E6 | The searches below give the first result shown | search test |
| E7 | Nothing appears on the page except approved words, the law and fixed labels | the exact-text test, run on both answers |
| E8 | Section 12 keeps its own page. The site map gains one address and loses none. Page titles are unique | site map test |
| E9 | On phone and desktop: a label opens the right words of law, the keyboard works, nothing scrolls sideways, and the main text shows within 2.5 seconds on a slow phone | browser checks |
| E10 | All of today's 489 tests and 35 browser checks still pass, except those that expect "delete my data" to open Section 12 | full run |
| E11 | Reviewers who did not build it give Ship for the code and Pass for security | review records |

## Searches for E6

| Typed | First result |
|---|---|
| delete my data | the new answer |
| Can I ask a company to delete my data? | the new answer |
| mera data delete karo | the new answer |
| delete my account | the new answer |
| erase my data | the new answer |
| remove my number | the new answer |
| photo hatao | the new answer |
| section 12 | Section 12 |
| withdraw consent | Section 6, as today |
| my data was leaked | the breach answer, as today |
| small shop | For organisations, as today |

"Shop ने मेरा नंबर ले लिया" must still not open the organisations page.

## Not included

- No new design, no change to the back end or the database.
- A preview comes first. Publishing needs a separate yes from Dilip.

## Approved wording

Dilip approved D1 to D20 on 27 December 2026 ("I approve all wording").

### The short answer

**D1.** Yes, if you agreed to the use of your data. When you ask, the organisation must delete it, unless it still needs the data for the purpose you agreed to, a law requires it to be kept, or an exemption applies.

**D2.** Deletion may not be immediate. The Rules make organisations keep personal data for at least one year after each use of it, even if you delete your account.

**D3.** Giving your data yourself for a stated purpose also counts as agreeing, if you did not say no to its use.

*Date note (fills itself in):* When this applies. The two Rules behind this answer, Rule 8 and Rule 14, apply from 13 May 2027. On (today’s date) they are not in force yet. We have not yet confirmed when the sections of the Act start.

### How to ask

**D4.** **Look on its website or app.** It must show how to make a request, and any details it needs to identify you.

**D5.** **Make the request that way.** Give only information that can be checked as genuine.

**D6.** A parent or lawful guardian can ask for a child under 18. A lawful guardian can ask for a person with a disability.

**D7.** The duty to delete starts when the organisation receives your request.

**D8.** We found no fixed number of days for finishing it, in the Act or the Rules.

### You can also take back your consent

**D9.** Unless an exemption applies, this must be about as easy as giving it was.

**D10.** The organisation must then delete the data, and have any company that processes it on its behalf do the same, unless a law requires it to be kept or an exemption applies. The one-year rule still applies.

**D11.** You may lose the service. The Act’s example is a shopping app. It may stop you placing new orders, but it cannot stop handling your data for an order you have already paid for.

### When it can or must keep your data

**D12.** **For at least one year.** The year runs from each time the data is processed, and covers the logs too. It is for government purposes the Rules list, such as national security or work done under a law. After that the organisation must delete them, unless another law or the Government requires longer, or an exemption applies.

**D13.** **When another law requires it.** The Act’s example is a bank that must by law keep records of its clients’ identity for ten years after an account is closed.

**D14.** **When the law allows use without your consent.** Examples are some uses for employment or in a medical emergency. The right to ask for deletion covers only data you agreed to share. But if you never agreed and the law does not allow the use, you can complain, as explained below.

**D15.** **When it is a government body.** The duty to delete, whether you ask or take back consent, does not apply to processing by the State or its bodies.

**D16.** **When another exemption applies.** Examples are data needed to enforce a legal right or claim, and data processed to investigate an offence.

**D17.** **When you made it public.** This law does not cover personal data that you have made public yourself, such as on social media. Only what you made public is left out, not everything the platform holds about you.

### If it refuses or does not reply

*Date note (fills itself in):* We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027.

**D18.** **Complain to the organisation first.** Unless an exemption applies, you have a right to a complaints process, and you must use it before going to the Board.

**D19.** It must respond within the period it publishes, which can be no more than ninety days.

**D20.** **Then complain to the Data Protection Board of India.** It first decides whether there are enough grounds for an inquiry.

### Note under the law

These are the passages this answer rests on, from the Gazette of India. The law says “she” and “her” for everyone. This answer covers only the Digital Personal Data Protection Act, 2023 and its Rules. It is not legal advice.

## Where each line comes from

| Line | Source | The law’s words | Note |
|---|---|---|---|
| D1 | Section 12(1), Section 12(3), Section 17(1) | “for the processing of which she has previously given consent” … “the Data Fiduciary shall erase her personal data unless retention of the same is necessary for the specified purpose or for compliance with any law” … “those of Chapter III and section 16 shall not apply” |  |
| D2 | Rule 8(3) | “for a minimum period of one year from the date of such processing” | Moved up: it affects almost everyone. “Even if” is from the Rule’s own example |
| D3 | Section 12(1), Section 7 | “including consent as referred to in clause (a) of section 7” … “for the specified purpose for which the Data Principal has voluntarily provided her personal data” | Section 7(a) |
| D4 | Rule 14(1)(a), Rule 14(1)(b) | “the details of the means using which a Data Principal may make a request” … “which may be required to identify her under its terms of service” |  |
| D5 | Rule 14(2), Section 15 | “using the means and furnishing the particulars required by such Data Fiduciary” … “to furnish only such information as is verifiably authentic, while exercising the right to correction or erasure” | Section 15(e) is a duty on the person asking |
| D6 | Section 2(f), Section 2(j) | “an individual who has not completed the age of eighteen years” … “a child, includes the parents or lawful guardian of such a child; (ii) a person with disability, includes her lawful guardian, acting on her behalf” |  |
| D7 | Section 12(3) | “upon receipt of such a request” |  |
| D8 | none | our reading: no provision sets one | The checker searched the whole law file and agrees. The ninety days in Rule 14(3) are for complaints |
| D9 | Section 6(4) | “the right to withdraw her consent at any time, with the ease of doing so being comparable to the ease with which such consent was given” |  |
| D10 | Section 8(7)(a), Section 8(7)(b), Rule 8(3) | “erase personal data, upon the Data Principal withdrawing her consent” … “cause its Data Processor to erase any personal data” … “for a minimum period of one year from the date of such processing” |  |
| D11 | Section 6(5) | “The consequences of the withdrawal referred to in sub-section (4) shall be borne by the Data Principal” | The example is the Illustration under Section 6(5) |
| D12 | Rule 8(3), Seventh Schedule | “after which the Data Fiduciary shall cause such personal data and logs to be erased” … “Use, by the State or any of its instrumentalities, of personal data of a Data Principal in the interest of sovereignty and integrity of India or security of the State” | Citing a Schedule needs a small change to the date note when the page is built |
| D13 | Section 8(7) | “Since retention is necessary for compliance with law, Y shall retain X’s personal data for the said period” |  |
| D14 | Section 12(1), Section 7(f), Section 7(i), Section 4(1), Section 13(1) | “for the processing of which she has previously given consent” … “for responding to a medical emergency involving a threat to the life or immediate threat to the health” … “for the purposes of employment” … “only in accordance with the provisions of this Act and for a lawful purpose” … “in respect of any act or omission of such Data Fiduciary” | Reworded after the second check: lacking consent never lets anyone keep data by itself |
| D15 | Section 17(4) | “In respect of processing by the State or any instrumentality of the State, the provisions of sub-section (7) of section 8 and sub-section (3) of section 12” |  |
| D16 | Section 17(1)(a), Section 17(1)(c) | “is necessary for enforcing any legal right or claim” … “prevention, detection, investigation or prosecution of any offence” |  |
| D17 | Section 3 | “personal data that is made or caused to be made publicly available by— (A) the Data Principal to whom such personal data relates” |  |
| D18 | Section 13(1), Section 13(3) | “the right to have readily available means of grievance redressal” … “shall exhaust the opportunity of redressing her grievance under this section before approaching the Board” | Your approved W5, word for word |
| D19 | Section 13(2), Rule 14(3) | “shall respond to any grievances” … “within a reasonable period not exceeding ninety days” | Your approved W6, word for word |
| D20 | Section 27(1)(b), Section 28(3) | “a breach in observance by a Data Fiduciary of its obligations in relation to her personal data or the exercise of her rights” … “whether there are sufficient grounds to proceed with an inquiry” | Your approved W7, with the Board’s full name |

## Left out on purpose

- Large shopping, gaming and social media platforms must delete the data of people who have been inactive for three years, with a warning at least forty-eight hours before (Rule 8(1) and (2), Third Schedule). It answers a different question.
- The right to have data corrected (Section 12(2)).
- The possible penalty (Section 33). The breach answer covers it.

## Longer quotes, 29 December 2026

The quotes from Sections 17(4) and 3(c) above were lengthened so that a phone shows the words "shall not apply" or "not apply to". The Section 17(1) quote now ends at "where—", so its limit shows too. The sentences did not change. Dilip approved this on 29 December 2026; see evals-see.md.
