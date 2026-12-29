/* The third plain answer: taking back consent (specs/plain-answers, AC14;
   checks E1 to E9 in evals-consent.md). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { readPage, bodyText, title, meta, canonical } from "./helpers/dist.js";
import record from "../src/data/answers/take-back-consent.json";
import breach from "../src/data/answers/personal-data-breach.json";
import deletion from "../src/data/answers/delete-my-data.json";
import passages from "../src/data/answers/passages.json";
import { cards, sample } from "virtual:answers";
import { ANSWERS } from "../src/data/answers/index.js";
import { QUESTIONS } from "../src/data/homeContent.js";
import { statusLines } from "../src/lib/answers.js";
import { citesOf, passageKey } from "../src/lib/answer-passages.js";
import { getProvision, displayLabel } from "../src/lib/law.js";
import { fingerprint, approvalOf } from "../scripts/check-answer-approval.mjs";
import { citeLabel } from "../src/components/law/LawPanel.jsx";

const route = "/questions/take-back-consent";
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
  it("holds all three approvals, and none survives a changed word", () => {
    expect(fingerprint(record)).toBe("799b9df015eb9a03745009b0bff0ffbc295ea4a4a2ee9b40096950167eb8a4de");
    expect(fingerprint(deletion)).toBe("df40403d37e16b9fa597efd80047cbd9d438dc5be4ade72c16bb3f248f8cb372");
    expect(fingerprint(breach)).toBe("b6557e6440c557f90172d6c66feb9733a8f9b470e74e937c2b119dc345e590e8");
    for (const r of [record, deletion, breach]) {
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
    expect(ids).toEqual(["S2-f", "S2-g", "S2-j", "S3", "S5-1", "S5-2", "S6-3", "S6-4", "S6-5", "S6-6", "S6-7", "S7", "S8-7", "S11-1", "S13-1", "S13-2", "S13-3", "S17-1", "S17-4", "S27-1", "S28-3", "R8-3", "R14-1", "R14-3", "SCH-SEVENTH"]);
  });
  it.each(ANSWERS.map((a) => [a.slug, a]))("no sentence of %s shows one label twice", (_, a) => {
    for (const b of a.sections.flatMap((s) => s.blocks).flatMap((x) => [x, ...(x.items || [])]).filter((x) => x.cites)) {
      const l = b.cites.map(citeLabel);
      expect(new Set(l).size, l.join()).toBe(l.length);
    }
  });
});

describe("e4: dates", () => {
  it("is right the day before and the day after", () => {
    expect(say("answer", before)).toBe("The two Rules behind this answer, Rule 8 and Rule 14, apply from 13 May 2027. On 12 May 2027 they are not in force yet. Section 2 has applied since 13 November 2025. Section 3, Section 5, Section 6, Section 7, Section 8, Section 11, Section 13, Section 17, Section 27 and Section 28 apply from 13 May 2027.");
    expect(say("answer", after)).toContain("Rule 8 and Rule 14, have been in force since 13 May 2027.");
    expect(say("steps", before)).toBe("You cannot use these steps yet. Section 13, Rule 14, Section 27 and Section 28 apply from 13 May 2027.");
    expect(html).not.toMatch(/\b(null|undefined|NaN)\b/);
  });
});

describe("e5, e8, e9: where it is found", () => {
  it("lists answers for the front page and search straight from the approved records", () => {
    expect(cards.map((c) => c.slug)).toEqual(QUESTIONS.filter((q) => q.answer).map((q) => q.answer));
    expect(cards.map((c) => c.slug)).toEqual(ANSWERS.map((a) => a.slug));
    for (const c of cards) expect(Object.keys(c).sort()).toEqual(["question", "rule", "slug"]);
    expect(cards.map((c) => c.question)).toEqual(ANSWERS.map((a) => a.question));
    expect(cards.map((c) => c.rule)).toEqual(["R7", "R8", "R8", "R14", "R14"]);
    const first = breach.sections[0].blocks[0];
    expect(sample).toEqual({ slug: breach.slug, text: first.text.split(/(?<=\.) /)[0], cite: first.cites[0], passage: passages[passageKey(first.cites[0])] });
  });
  it("has its own title, description and address, and Section 6 keeps its page", () => {
    expect(title(html)).toBe("Can I take back my consent? | DPDPA Wiki");
    expect(meta(html, "description")).toBe(blocks.filter((b) => b.lead).map((b) => b.text).join(" "));
    expect(canonical(html)).toBe(`https://dpdpa.wiki${route}`);
    expect(html).toContain('content="index, follow');
    expect(readPage("/act/section-6")).toContain("Section 6");
    const xml = fs.readFileSync(new URL("../dist/sitemap.xml", import.meta.url), "utf8");
    expect(xml).toContain(`<loc>https://dpdpa.wiki${route}</loc>`);
  });
});
