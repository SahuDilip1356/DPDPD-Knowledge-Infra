/* The fifth plain answer: complaints (specs/plain-answers, checks E1 to E9 and
   E11 in evals-complaints.md). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { readPage, builtRoutes, bodyText, title, meta, canonical } from "./helpers/dist.js";
import { ANSWERS, getAnswer } from "../src/data/answers";
import passages from "../src/data/answers/passages.json";
import { statusLines } from "../src/lib/answers.js";
import { citesOf, passageKey, citeKey, citeProblems } from "../src/lib/answer-passages.js";
import { getProvision, displayLabel, formatDate } from "../src/lib/law.js";
import { startOf } from "../src/lib/dates.js";
import { find } from "../src/lib/search.js";
import { fingerprint, approvalOf } from "../scripts/check-answer-approval.mjs";

const route = "/questions/complain";
const record = getAnswer("complain");
const html = readPage(route) || "";
const text = bodyText(html);
const blocks = record?.sections.flatMap((s) => s.blocks) || [];
const say = (today, lookup = getProvision) => statusLines({ kind: "own", record, section: record.sections[0], block: blocks.find((b) => b.kind === "when"), today, lookup, name: displayLabel }).join(" ");
const before = new Date("2027-05-12T18:29:00Z"); // 23:59 in India on 12 May
const after = new Date("2027-05-12T18:31:00Z"); // 00:01 in India on 13 May

describe("e1, e2: approved words, and the other answers untouched", () => {
  it("is approved, and a changed word, link or date note is not", () => {
    expect(approvalOf(record)).toBeNull();
    for (const spoil of [
      (r) => { r.sections[0].blocks[0].text += " "; },
      (r) => { r.sections.flatMap((s) => s.blocks).find((b) => b.link).link.href = "https://example.com/"; },
      (r) => { r.sections.flatMap((s) => s.blocks).find((b) => b.kind === "when").ahead += " "; }
    ]) { const bad = structuredClone(record); spoil(bad); expect(approvalOf(bad)).toBe("changed since approval"); }
  });
  it("leaves the four live approvals as they were", () => {
    expect(Object.fromEntries(ANSWERS.filter((a) => a !== record).map((a) => [a.slug, fingerprint(a)]))).toEqual({
      "personal-data-breach": "9031f6c275beba7680307ffc14cbb6e0272c0762b5ce88316f7600e940cd5edc",
      "delete-my-data": "df40403d37e16b9fa597efd80047cbd9d438dc5be4ade72c16bb3f248f8cb372",
      "take-back-consent": "799b9df015eb9a03745009b0bff0ffbc295ea4a4a2ee9b40096950167eb8a4de",
      "see-my-data": "a8d155aa4b9c897742fa499ff9695cdda19b272686a8fec4f3d83e25799b609c"
    });
  });
  it("says all 30 lines, in order, under their headings", () => {
    expect(blocks.filter((b) => b.text)).toHaveLength(30);
    let at = 0;
    for (const s of record.sections) for (const t of [s.heading, ...s.blocks.filter((b) => b.text).flatMap((b) => [b.strong, b.text])].filter(Boolean)) {
      const i = text.replace(/dpbi\.gov\.in ,/g, "dpbi.gov.in,").indexOf(t, at);
      expect(i, t).toBeGreaterThanOrEqual(at);
      at = i;
    }
  });
});

describe("e3: the law beside it", () => {
  it("shows every cited passage whole, and no sentence repeats a label", () => {
    for (const key of new Set(citesOf(record).map(passageKey))) expect(text, key).toContain(passages[key]);
    for (const b of blocks) { const keys = (b.cites || []).map(citeKey); expect(new Set(keys).size, b.text).toBe(keys.length); }
  });
});

describe("e4: dates", () => {
  it("is right the day before and on the day", () => {
    expect(say(before)).toBe("Your right to complain, to the organisation and to the Board, starts on 13 May 2027. On 12 May 2027 it is not in force yet.");
    expect(say(after)).toBe("Your right to complain, to the organisation and to the Board, has been in force since 13 May 2027.");
    expect(text).toContain("When this applies. Your right to complain, to the organisation and to the Board,");
    expect(html).not.toMatch(/\b(null|undefined|NaN)\b/);
  });
  it("stops if the sections behind the right to complain do not start together, or have no date", () => {
    for (const l of ["S13", "S27", "S28"]) for (const from of ["2027-06-01", null]) {
      expect(() => say(before, (x) => ({ ...getProvision(x), ...(x === l ? { in_force_from: from } : {}) })), `${l} ${from}`).toThrow(/status template/);
    }
  });
  it("writes no date in its text that the law file does not give", () => {
    const law = formatDate(startOf(getProvision("S44"), { unit: "2" }));
    expect(law).toBe(formatDate(startOf(getProvision("S13"))));
    const said = blocks.flatMap((b) => `${b.strong || ""} ${b.text || ""}`.match(/\d{1,2} \w+ 20\d\d/g) || []);
    expect([...new Set(said)].sort()).toEqual([law, "29 December 2026"].sort()); // the second is the day the Board's website was read
  });
  it("shows a date beside every passage", () => {
    const metas = [...html.matchAll(/<p class="passage-meta">([\s\S]*?)<\/p>/g)].map((m) => m[1]);
    expect(metas.length).toBeGreaterThan(20);
    for (const m of metas) expect(m).toMatch(/(Applies from|In force since) /);
  });
});

describe("e5, e9: where it is found", () => {
  it("is on the front page, in place of the old question", () => {
    const front = readPage("/");
    expect(front).toContain(`href="${route}"`);
    expect(bodyText(front)).toContain(record.question);
    expect(bodyText(front)).not.toMatch(/Where do I complain\?/);
  });
  it("has its own title, description and address, and Section 13 keeps its page", () => {
    expect(title(html)).toBe("Where do I complain about how a company handles my data? | DPDPA Wiki");
    expect(meta(html, "description")).toBe(blocks.filter((b) => b.lead).map((b) => b.text).join(" "));
    expect(canonical(html)).toBe(`https://dpdpa.wiki${route}`);
    expect(html).toContain('content="index, follow');
    expect(readPage("/act/section-13")).toContain("Section 13");
    const titles = builtRoutes().filter((r) => !r.startsWith("/workspace")).map((r) => title(readPage(r)));
    expect(new Set(titles).size).toBe(titles.length);
    const xml = fs.readFileSync(new URL("../dist/sitemap.xml", import.meta.url), "utf8");
    expect(xml).toContain(`<loc>https://dpdpa.wiki${route}</loc>`);
  });
});

describe("e6: searches", () => {
  const today = new Date("2026-12-29T06:00:00Z");
  it.each([
    ["Where do I complain?", route], ["Where do I complain about how a company handles my data?", route], ["how do I complain", route],
    ["complain to the board", route], ["company did not reply to my complaint", route], ["grievance officer", route],
    ["shikayat kahan kare", route], ["false complaint", route], ["complaint against consent manager", route],
    ["complaint to delete my data", route], ["withdraw my complaint", route], ["complain about access", route],
    ["section 13", "/act/section-13"], ["section 12 complaint", "/act/section-12"],
    ["complaint about a leak", "/questions/personal-data-breach"], ["data protection board", "/act/section-18"],
    ["appeal", "/act/section-29"], ["can I get compensation", "/questions/personal-data-breach"]
  ])("%s", (typed, to) => expect(find(typed, today)[0]?.to).toBe(to));
});

describe("e11: the Board's website", () => {
  const { provisions } = JSON.parse(fs.readFileSync(new URL("../src/data/law/provisions.json", import.meta.url), "utf8"));
  const law = new Map(provisions.map((p) => [p.label, p]));
  const glossary = JSON.parse(fs.readFileSync(new URL("../src/data/law/glossary.json", import.meta.url), "utf8"));
  it("stops the build if the name shown is not the website opened, or sits where no link is drawn", () => {
    for (const spoil of [
      (p) => { p.link.href = "https://dpbi.gov.in.example.com/x"; },
      (p) => { p.link.href = "https://example.com/dpbi.gov.in/"; },
      (p) => { p.text = "Read how to complain at dpbi.gov.in"; },
      (p) => { p.text = "Read how to complain at dpbi.gov.in."; }
    ]) {
      const bad = structuredClone(record);
      spoil(bad.sections.flatMap((s) => s.blocks).find((x) => x.link));
      expect(citeProblems(bad, law, glossary).join()).toMatch(/its link must/);
    }
    expect(citeProblems(record, law, glossary)).toEqual([]);
  });
  it("stops the build if the link is not https, or its name is not in the sentence", () => {
    expect(citeProblems(record, law, glossary)).toEqual([]);
    for (const spoil of [(l) => { l.href = l.href.replace("https", "http"); }, (l) => { l.href = "javascript:alert(1)"; }, (l) => { l.text = "dpbi.gov.example"; }]) {
      const bad = structuredClone(record);
      spoil(bad.sections.flatMap((s) => s.blocks).find((b) => b.link).link);
      expect(citeProblems(bad, law, glossary).join()).toMatch(/its link must be https and named/);
    }
  });
  it("is a link to its page on complaints, with the approved words unchanged", () => {
    const links = [...html.matchAll(/<a class="answer-out"([^>]*)>([^<]*)<\/a>/g)];
    expect(links).toHaveLength(1);
    expect(links[0][1]).toContain('href="https://dpbi.gov.in/how-to-register-a-complaint/"');
    expect(links[0][1]).toMatch(/rel="noopener noreferrer"/);
    expect(links[0][2]).toBe("dpbi.gov.in");
  });
});
