/* The fourth plain answer: seeing your data (specs/plain-answers, AC15;
   checks E1 to E5 and E9 in evals-see.md). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { readPage, bodyText, title, meta, canonical } from "./helpers/dist.js";
import record from "../src/data/answers/see-my-data.json";
import consent from "../src/data/answers/take-back-consent.json";
import breach from "../src/data/answers/personal-data-breach.json";
import deletion from "../src/data/answers/delete-my-data.json";
import passages from "../src/data/answers/passages.json";
import { statusLines } from "../src/lib/answers.js";
import { citesOf, passageKey } from "../src/lib/answer-passages.js";
import { getProvision, displayLabel } from "../src/lib/law.js";
import { fingerprint, approvalOf } from "../scripts/check-answer-approval.mjs";

const route = "/questions/see-my-data";
const html = readPage(route) || "";
const text = bodyText(html);
const blocks = record.sections.flatMap((s) => s.blocks);
const say = (kind, today) => {
  const section = record.sections.find((s) => s.blocks.some((b) => b.status === kind));
  return statusLines({ kind, record, section, today, lookup: getProvision, name: displayLabel }).join(" ");
};
const before = new Date("2027-05-12T18:29:00Z"); // 23:59 in India on 12 May
const after = new Date("2027-05-12T18:31:00Z"); // 00:01 in India on 13 May

describe("e1, e2: approved words, and the other answers untouched", () => {
  it("holds all four approvals, and none survives a changed word", () => {
    expect(fingerprint(record)).toBe("d25f8413a7682ba68a15202018e6d79716b38b5d90175064f60c08070740a548");
    expect(fingerprint(consent)).toBe("20df9ee7ca933e6917d659b82b4f6d2982067f460f9bab5539f9c87d7ff428fa");
    expect(fingerprint(deletion)).toBe("2e69d9ef29638a47c22b6a47a0b907efffb3927b7efb26864698e090b4def282");
    expect(fingerprint(breach)).toBe("29de54bc1b55e5228c4dad8787a5adb8f43a31772fa48eae50d4ec2175e0b03e");
    for (const r of [record, consent, deletion, breach]) {
      expect(approvalOf(r)).toBeNull();
      const bad = structuredClone(r);
      bad.sections[0].blocks[0].text += " ";
      expect(approvalOf(bad)).toBe("changed since approval");
    }
  });
  it("says all 24 lines, in order, under their headings", () => {
    expect(blocks.filter((b) => b.text)).toHaveLength(24);
    let at = 0;
    for (const s of record.sections) for (const t of [s.heading, ...s.blocks.filter((b) => b.text).flatMap((b) => [b.strong, b.text])].filter(Boolean)) {
      const i = text.indexOf(t, at);
      expect(i, t).toBeGreaterThanOrEqual(at);
      at = i;
    }
  });
});

describe("e3: the law beside it", () => {
  it("shows every cited passage whole, in the law's order", () => {
    for (const key of new Set(citesOf(record).map(passageKey))) expect(text, key).toContain(passages[key]);
    const ids = [...html.matchAll(/<article class="passage" id="law-([^"]+)"/g)].map((m) => m[1]);
    expect(ids).toEqual(["S2-f", "S2-j", "S2-x", "S3", "S6-3", "S7", "S8-9", "S11-1", "S11-2", "S12-1", "S12-3", "S13-1", "S13-2", "S13-3", "S17-1", "S17-2", "S17-3", "S17-5", "S27-1", "S28-3", "S38-1", "R14-1", "R14-2", "R14-3", "R23-2"]);
  });
});

describe("v19 and v21: the conditions the second review found missing", () => {
  it("says who the loan is from, and that the data is already public", () => {
    expect(text).toContain("defaulted on a loan from a bank or other financial institution, if the checks follow other laws on disclosing information.");
    expect(text).toContain("When you made it public, or someone else did because a law requires it.");
    expect(text).toContain("or that someone else has made public because a law requires it.");
    expect(text).not.toContain("must make public by law");
  });
  it("quotes those conditions too", () => {
    const quoted = citesOf(record).map((c) => c.words);
    expect(quoted.some((w) => /defaulted .* taken from a financial institution, subject to .* any other law for the time being in force$/.test(w))).toBe(true);
    expect(quoted.some((w) => /to make such personal data publicly available$/.test(w))).toBe(true);
  });
});

describe("e4: dates", () => {
  it("is right the day before and the day after", () => {
    expect(say("answer", before)).toBe("The two Rules behind this answer, Rule 14 and Rule 23, apply from 13 May 2027. On 12 May 2027 they are not in force yet. Section 2 and Section 38 have applied since 13 November 2025. Section 3, Section 6, Section 7, Section 8, Section 11, Section 12, Section 13, Section 17, Section 27 and Section 28 apply from 13 May 2027.");
    expect(say("answer", after)).toContain("Rule 14 and Rule 23, have been in force since 13 May 2027.");
    expect(say("steps", before)).toBe("You cannot use all of these steps yet. Section 13, Rule 14, Section 27 and Section 28 apply from 13 May 2027.");
    expect(html).not.toMatch(/\b(null|undefined|NaN)\b/);
  });
});

describe("e2: the one corrected sentence", () => {
  it("is on the deletion and consent pages, and the old one is on none", () => {
    for (const r of [deletion, consent]) {
      const page = bodyText(readPage(`/questions/${r.slug}`));
      expect(page.split("Other data the platform holds about you is not left out for this reason.")).toHaveLength(2);
      expect(page).not.toContain("Only what you made public is left out");
    }
  });
});

describe("e9: where it is found", () => {
  it("has its own title, description and address, and Section 11 keeps its page", () => {
    expect(title(html)).toBe("Can I see the data a company has about me? | DPDPA Wiki");
    expect(meta(html, "description")).toBe(blocks.filter((b) => b.lead).map((b) => b.text).join(" "));
    expect(canonical(html)).toBe(`https://dpdpa.wiki${route}`);
    expect(html).toContain('content="index, follow');
    expect(readPage("/act/section-11")).toContain("Section 11");
    const xml = fs.readFileSync(new URL("../dist/sitemap.xml", import.meta.url), "utf8");
    expect(xml).toContain(`<loc>https://dpdpa.wiki${route}</loc>`);
  });
});
