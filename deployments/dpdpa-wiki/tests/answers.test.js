/* What a plain answer says about dates (specs/plain-answers, AC7, E7). */
import { describe, it, expect } from "vitest";
import record from "../src/data/answers/personal-data-breach.json";
import { STATUS, passageStatus, statusLines } from "../src/lib/answers.js";
import { getProvision, displayLabel } from "../src/lib/law.js";

const before = new Date("2027-05-12T18:29:00Z"); // 23:59 in India on 12 May
const after = new Date("2027-05-12T18:31:00Z"); // 00:01 in India on 13 May
const steps = record.sections.find((s) => s.id === "steps");
const dated = (dates) => (label) => ({ ...getProvision(label), ...(label in dates ? { in_force_from: dates[label] } : {}) });
const say = (kind, today, dates = {}) => statusLines({ kind, record, section: steps, today, lookup: dated(dates), name: displayLabel }).join(" ");
const ACT = ["S8", "S13", "S17", "S27", "S28", "S33", "S34", "S2"];
const all = (iso) => Object.fromEntries(ACT.map((l) => [l, iso]));
const none = all(null); // a section whose date nobody has confirmed

describe("ac7: the answer's status follows the law file", () => {
  it("S1 and S3: before the Rules start, no section dated", () => {
    expect(say("answer", before, none)).toBe(
      "The two Rules behind this answer, Rule 7 and Rule 14, apply from 13 May 2027. On 12 May 2027 they are not in force yet. We have not yet confirmed when the sections of the Act start.");
  });
  it("S2: from the day they start, no section dated", () => {
    expect(say("answer", after, none)).toBe(
      "The two Rules behind this answer, Rule 7 and Rule 14, have been in force since 13 May 2027. We have not yet confirmed when the sections of the Act start.");
  });
  it("S4: some sections dated, then all", () => {
    expect(say("answer", before, { ...none, S8: "2027-05-13", S13: "2027-05-13" })).toContain(
      "Section 8 and Section 13 apply from 13 May 2027. We have not yet confirmed when the other sections start.");
    expect(say("answer", after, { ...none, S2: "2025-11-13" })).toContain("Section 2 has applied since 13 November 2025.");
    const done = say("answer", after, all("2027-05-13"));
    expect(done).toContain("Section 2, Section 8, Section 13, Section 17, Section 27, Section 28, Section 33 and Section 34 have applied since 13 May 2027.");
    expect(done).not.toMatch(/not yet confirmed/);
  });
});

describe("ac7: the note beside the steps", () => {
  it("S5: while a section has no date", () => {
    expect(say("steps", before, none)).toBe("We have not yet confirmed whether you can use these steps today. The ninety-day limit applies from 13 May 2027.");
    expect(say("steps", after, none)).toBe("We have not yet confirmed whether you can use these steps today. The ninety-day limit has applied since 13 May 2027.");
  });
  it("S6: all dates known, some ahead", () => {
    expect(say("steps", before, all("2025-11-13"))).toBe("You cannot use all of these steps yet. Rule 14 applies from 13 May 2027.");
  });
  it("S7: nothing once everything is in force", () => expect(say("steps", after, all("2025-11-13"))).toBe(""));
});

describe("ac7: a template that no longer fits stops the page", () => {
  it("when the two Rules start on different days", () => {
    expect(() => say("answer", before, { R14: "2027-06-01" })).toThrow(/status template/);
  });
});

describe("ac7: the date line beside a passage", () => {
  const R7 = getProvision("R7");
  it("S8 to S10: ahead, in force, not known", () => {
    expect(passageStatus(R7, before)).toBe("Applies from 13 May 2027.");
    expect(passageStatus(R7, after)).toBe("In force since 13 May 2027.");
    expect(passageStatus({ ...R7, in_force_from: null }, after)).toBe("Start date still being checked.");
  });
  it("comes from the approved templates", () => {
    for (const k of ["passageAhead", "passageInForce", "passageUnknown"]) expect(STATUS[k], k).toBeTruthy();
  });
});
