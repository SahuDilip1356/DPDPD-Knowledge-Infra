/* The second plain answer: deleting your data (specs/plain-answers, AC13;
   checks E1 to E8 in evals-deletion.md). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { readPage, bodyText, title, meta, canonical } from "./helpers/dist.js";
import record from "../src/data/answers/delete-my-data.json";
import breach from "../src/data/answers/personal-data-breach.json";
import passages from "../src/data/answers/passages.json";
import { ANSWERS } from "../src/data/answers/index.js";
import { statusLines } from "../src/lib/answers.js";
import { citesOf, passageKey } from "../src/lib/answer-passages.js";
import { getProvision, displayLabel } from "../src/lib/law.js";
import { fingerprint, approvalOf } from "../scripts/check-answer-approval.mjs";
import { citeLabel } from "../src/components/law/LawPanel.jsx";

const route = "/questions/delete-my-data";
const html = readPage(route) || "";
const text = bodyText(html);
const before = new Date("2027-05-12T18:29:00Z"); // 23:59 in India on 12 May
const after = new Date("2027-05-12T18:31:00Z"); // 00:01 in India on 13 May
const say = (kind, today, lookup = getProvision) => {
  const section = record.sections.find((s) => s.blocks.some((b) => b.status === kind));
  return statusLines({ kind, record, section, today, lookup, name: displayLabel }).join(" ");
};

describe("e1, e2: approved words, and the breach answer untouched", () => {
  it("holds both approvals, and neither survives a changed word", () => {
    expect(fingerprint(record)).toBe("2e69d9ef29638a47c22b6a47a0b907efffb3927b7efb26864698e090b4def282");
    expect(fingerprint(breach)).toBe("29de54bc1b55e5228c4dad8787a5adb8f43a31772fa48eae50d4ec2175e0b03e");
    for (const r of [record, breach]) {
      expect(approvalOf(r)).toBeNull();
      const bad = structuredClone(r);
      bad.sections[0].blocks[0].text = bad.sections[0].blocks[0].text.replace("must", "should");
      expect(approvalOf(bad)).toBe("changed since approval");
    }
  });
  it("says every sentence, in order, under its headings", () => {
    let at = 0;
    for (const s of record.sections) for (const t of [s.heading, ...s.blocks.filter((b) => b.text).flatMap((b) => [b.strong, b.text])].filter(Boolean)) {
      const i = text.indexOf(t, at);
      expect(i, t).toBeGreaterThanOrEqual(at);
      at = i;
    }
  });
});

describe("e3: the law beside it", () => {
  it("shows every cited passage, in the law's order: sections, Rules, Schedules", () => {
    for (const key of new Set(citesOf(record).map(passageKey))) expect(text, key).toContain(passages[key]);
    const ids = [...html.matchAll(/<article class="passage" id="law-([^"]+)"/g)].map((m) => m[1]);
    expect(ids).toEqual(["S2-f", "S2-j", "S3", "S4-1", "S6-4", "S6-5", "S7", "S8-7", "S12-1", "S12-3", "S13-1", "S13-2", "S13-3", "S15", "S17-1", "S17-4", "S27-1", "S28-3", "R8-3", "R14-1", "R14-2", "R14-3", "SCH-SEVENTH"]);
  });
  it("names the clause a phrase sits in, so no two labels in a sentence read the same", () => {
    const labels = (words) => record.sections.flatMap((s) => s.blocks).find((b) => b.text?.startsWith(words)).cites.map(citeLabel);
    expect(labels("Giving your data yourself")).toEqual(["Section 12(1)", "Section 7(a)"]);
    expect(labels("Give only information")).toEqual(["Rule 14(2)", "Section 15(e)"]);
    expect(labels("Examples are some uses")).toEqual(["Section 12(1)", "Section 7(f)", "Section 7(i)", "Section 4(1)", "Section 13(1)"]);
    expect(labels("This law does not cover")).toEqual(["Section 3(c)"]);
    expect(labels("The year runs")).toEqual(["Rule 8(3)", "Seventh Schedule"]);
    expect(citesOf(breach).map(citeLabel)).toContain("Section 34");
    for (const b of record.sections.flatMap((s) => s.blocks).filter((x) => x.cites)) {
      const l = b.cites.map(citeLabel);
      expect(new Set(l).size, l.join()).toBe(l.length);
    }
  });
});

describe("e4: dates", () => {
  const ahead = "The two Rules behind this answer, Rule 8 and Rule 14, apply from 13 May 2027. On 12 May 2027 they are not in force yet. Section 2 has applied since 13 November 2025. Section 3, Section 4, Section 6, Section 7, Section 8, Section 12, Section 13, Section 15, Section 17, Section 27 and Section 28 apply from 13 May 2027.";
  it("is right the day before and the day after, with the Schedule under its Rule", () => {
    expect(say("answer", before)).toBe(ahead);
    expect(say("answer", after)).toBe("The two Rules behind this answer, Rule 8 and Rule 14, have been in force since 13 May 2027. Section 2 has applied since 13 November 2025. Section 3, Section 4, Section 6, Section 7, Section 8, Section 12, Section 13, Section 15, Section 17, Section 27 and Section 28 have applied since 13 May 2027.");
    expect(say("steps", before)).toBe("You cannot use all of these steps yet. Section 13, Rule 14, Section 27 and Section 28 apply from 13 May 2027.");
    expect(html).not.toMatch(/\b(null|undefined|NaN)\b/);
  });
  it("stops if the Schedule and its Rule start on different days, or its Rule is not cited", () => {
    const moved = (l) => ({ ...getProvision(l), ...(l === "SCH-SEVENTH" ? { in_force_from: "2027-06-01" } : {}) });
    expect(() => say("answer", before, moved)).toThrow(/status template/);
    const other = (l) => ({ ...getProvision(l), ...(l === "SCH-SEVENTH" ? { title: "Seventh Schedule (see rule 23(1))" } : {}) });
    expect(() => say("answer", before, other)).toThrow(/status template/);
  });
});

describe("e4: every Schedule to the Rules is read under each Rule it names", () => {
  it.each([["SCH-FIRST", ["R4"]], ["SCH-SECOND", ["R5", "R16"]], ["SCH-THIRD", ["R8"]], ["SCH-FOURTH", ["R12"]], ["SCH-FIFTH", ["R18"]], ["SCH-SIXTH", ["R21"]], ["SCH-SEVENTH", ["R8", "R23"]]])("%s", (schedule, rules) => {
    // The date sentence is written for two Rules, so a second one, not named by the Schedule, stands beside each.
    const other = { ...getProvision("R1"), label: "R99", number: "99", in_force_from: getProvision(schedule).in_force_from };
    const lines = (rule, moved = {}) => () => {
      const section = { blocks: [{ cites: [{ provision: rule }, { provision: "R99" }, { provision: schedule }] }] };
      const lookup = (l) => (l === "R99" ? other : { ...getProvision(l), ...(l === rule ? moved : {}) });
      return statusLines({ kind: "answer", record: { sections: [section] }, section, today: before, lookup, name: displayLabel });
    };
    for (const r of rules) {
      expect(lines(r), r).not.toThrow();
      expect(lines(r, { in_force_from: "2030-01-01" }), r).toThrow(/does not start with a cited Rule/);
    }
    expect(lines("R2")).toThrow(/does not start with a cited Rule/);
  });
});

describe("e5, e8: where it is found", () => {
  it("is on the front page, whose sample is still the breach answer", () => {
    const front = readPage("/");
    expect(front).toContain(`href="${route}"`);
    expect(ANSWERS[0].slug).toBe("personal-data-breach");
    expect(bodyText(front)).toContain("Every answer shows its source If a breach affects you");
  });
  it("has its own title, description and address, and Section 12 keeps its page", () => {
    expect(title(html)).toBe("Can I ask a company to delete my data? | DPDPA Wiki");
    expect(meta(html, "description")).toBe(record.sections[0].blocks.filter((b) => b.lead).map((b) => b.text).join(" "));
    expect(canonical(html)).toBe(`https://dpdpa.wiki${route}`);
    expect(html).toContain('content="index, follow');
    expect(readPage("/act/section-12")).toContain("Right to correction and erasure of personal data");
    const xml = fs.readFileSync(new URL("../dist/sitemap.xml", import.meta.url), "utf8");
    expect(xml.match(/<loc>/g)).toHaveLength(134);
  });
});
