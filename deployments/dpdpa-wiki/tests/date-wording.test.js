/* The nineteen wording fixes Dilip approved on 29 December 2026
   (specs/plain-answers/evals-complaints.md, C1 to C19). Read from the built pages. */
import { describe, it, expect } from "vitest";
import { readPage, bodyText, builtRoutes, jsonLd } from "./helpers/dist.js";
import { getProvision, displayLabel } from "../src/lib/law.js";
import { startOf } from "../src/lib/dates.js";
import { statusLines } from "../src/lib/answers.js";
import { citesOf } from "../src/lib/answer-passages.js";
import { ANSWERS } from "../src/data/answers/index.js";
import { FAQ } from "../src/data/homeContent.js";

const MAY27 = "2027-05-13";
const M1 = "/learn/what-is-dpdpa";
const page = (r) => bodyText(readPage(r));
// The prose as a reader sees it: links run on, and the course's date badges are not part of the sentence.
const prose = (r) => readPage(r).replace(/<span class="cite-badge">[^<]*<\/span>/g, "").replace(/<[^>]+>/g, "")
  .replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&").replace(/\s+/g, " ");
const start = (provision, unit) => startOf(getProvision(provision), { provision, unit });

const NEW = {
  C1: [M1, "From 13 May 2027 the IT Act will no longer carry the provision numbered 43A. Until then it still does."],
  C2: [M1, "the IT Act loses its data-protection compensation provision on 13 May 2027, and"],
  C3: [M1, "Omitted from 13 May 2027"],
  C4: [M1, "From 13 May 2027, also names “the Digital Personal Data Protection Act, 2023”"],
  C5: [M1, "From 13 May 2027, Section 44(2) amends the Information Technology Act, 2000 in three ways. Its provision numbered 43A will be omitted (Section 44(2)(a))."],
  C5b: [M1, "does not override, will also name the Digital Personal Data Protection Act, 2023 (Section 44(2)(b)). And one of its rule-making clauses, lettered (ob), will be omitted (Section 44(2)(c))."],
  C6: [M1, "Each rule is laid before both Houses for thirty days, and it can be modified or annulled only if both Houses agree."],
  C6b: [M1, "laid before both Houses for thirty days, and it can be modified or annulled only if both Houses agree. Section 42"],
  C8: ["/learn/core-rules", "Section 5(2) deals with consent given before 13 May 2027, when Section 5 starts."],
  C8b: ["/learn/in-your-business", "Where consent was given before 13 May 2027, when Section 5 starts, give the notice"],
  C8c: ["/learn/in-your-business", "Members who joined before 13 May 2027, when Section 5 starts, receive the same notice"],
  C10: [M1, "the sections start on notified dates, and each section's page shows its own."],
  C11: [M1, "hollow dots are still ahead. The Act's own sections start on the same three dates, by a separate notification under Section 1(2)."],
  C12: [M1, "The Act's own sections start on the same three dates, by a separate notification under Section 1(2), so check the provision page for any section you rely on."],
  C13: ["/learn/core-rules", "apply from 13 May 2027; so do Sections 4 to 8, except Section 6(9), which started on 13 November 2026."],
  C16: [M1, "Second, the Act and the Rules start on the same three dates, but each has its own notification. Rule 1 sets out which rules apply from which date,"],
  C17: [M1, "The words in quotation marks on the right are from Section 44. The dates come from the notification that starts it. The descriptions on the left"],
  C14: ["/for-organisations", "with the section or Rule beside every line and the date it applies from."]
};
const OPENINGS = [
  ["Who does the DPDP Act apply to?", "From 13 May 2027, it applies to anyone processing digital personal data in India,", "S3"],
  ["What is the penalty for a data breach in India?", "From 13 May 2027, failing to take reasonable security safeguards carries a penalty of up to ₹250 crore.", "S33"],
  ["What must a consent notice contain?", "From 13 May 2027, it must describe the personal data being sought,", "S5"],
  ["What is a Significant Data Fiduciary?", "From 13 May 2027, a class the Central Government may notify", "S10"],
  ["How is children's data treated under the DPDP Act?", "Anyone under 18 is a child. From 13 May 2027, verifiable consent from a parent or lawful guardian is required before processing. From the same date, tracking, behavioural monitoring and targeted advertising directed at children are prohibited, though the Government may exempt certain classes of Data Fiduciary.", "S9"],
  ["Do I need a Data Protection Officer?", "Only if you are a Significant Data Fiduciary, and only from 13 May 2027. The officer has to be based in India and answerable to the board of directors or equivalent. From the same date, every Data Fiduciary must publish the contact details of someone able to answer questions about processing.", "S10"],
  ["What rights do individuals have?", "From 13 May 2027, a Data Principal can obtain a summary", "S11"]
];

describe("the approved wording is on the pages", () => {
  for (const [id, [route, words]] of Object.entries(NEW)) it(id, () => expect(prose(route)).toContain(words));
  it("C9: each common question opens with its date, on the page and in the search data", () => {
    const html = readPage("/for-organisations");
    const data = jsonLd(html).find((j) => j["@type"] === "FAQPage").mainEntity;
    for (const [q, opening] of OPENINGS) {
      expect(FAQ.find((f) => f.q === q).a.startsWith(opening), q).toBe(true);
      expect(bodyText(html), q).toContain(opening);
      expect(data.find((d) => d.name === q).acceptedAnswer.text.startsWith(opening), q).toBe(true);
    }
  });
});

describe("the old wording is on no page", () => {
  const GONE = [/no longer carries the provision/i, /either House may/i, /before the Act commenced/i, /does not restate/i,
    /You cannot use all of these steps/i, /start on the dates the Central Government notifies/i, /for the Rules, the date each applies/i,
    /both Houses together/i, /comes from the Rules rather than the Act/i, /words on the right are quoted/i, /only Significant Data Fiduciaries must appoint/i, /These rules start on 13 May 2027/i];
  it("C1, C6 to C8 and C10 to C19", () => {
    for (const r of builtRoutes()) for (const g of GONE) expect(page(r), `${r} ${g}`).not.toMatch(g);
    for (const r of [M1, "/learn/core-rules", "/learn/in-your-business"]) for (const g of GONE) expect(prose(r), `${r} ${g}`).not.toMatch(g);
  });
});

describe("the new wording is true to the law file", () => {
  it("every date it gives is the date held for that part", () => {
    for (const s of ["S3", "S4", "S5", "S7", "S8", "S9", "S10", "S11", "S33"]) expect(start(s), s).toBe(MAY27);
    for (const u of ["1", "2", "3", "4", "5", "6", "7", "8", "10"]) expect(start("S6", u), `6(${u})`).toBe(MAY27);
    expect(start("S6", "9")).toBe("2026-11-13");
    expect(start("S44", "2")).toBe(MAY27);
    expect(start("S8", "9")).toBe(MAY27);
    expect(start("S2")).toBe("2025-11-13"); // "child", Section 2(f)
    for (const [q, , s] of OPENINGS) expect(start(s), q).toBe(MAY27);
  });
  it("C6: Section 41 needs both Houses to agree", () => {
    expect(JSON.stringify(getProvision("S41"))).toMatch(/both Houses agree/);
  });
  // "You cannot use these steps yet" is only true if no step can be used that day.
  it("C7: whenever the note shows, every step still rests on law that has not started", () => {
    const days = ["2025-11-12", "2025-11-13", "2026-11-12", "2026-11-13", "2026-12-29", "2027-05-12", MAY27];
    let shown = 0;
    for (const record of ANSWERS) for (const section of record.sections.filter((s) => s.blocks.some((b) => b.status === "steps"))) {
      for (const day of days) {
        const lines = statusLines({ kind: "steps", record, section, today: new Date(`${day}T12:00:00+05:30`), lookup: getProvision, name: displayLabel });
        if (!lines.length) continue;
        shown += 1;
        expect(lines[0]).toBe("You cannot use these steps yet.");
        for (const c of citesOf({ sections: [section] })) {
          expect(startOf(getProvision(c.provision), c) > day, `${record.slug} ${day} ${JSON.stringify(c)}`).toBe(true);
        }
      }
    }
    expect(shown).toBeGreaterThan(0);
  });
});
