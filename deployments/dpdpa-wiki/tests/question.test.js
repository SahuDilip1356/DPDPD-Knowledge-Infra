/* The breach answer as built (specs/plain-answers, AC3, AC6; E3, E6). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import record from "../src/data/answers/personal-data-breach.json";
import passages from "../src/data/answers/passages.json";
import { readPage, bodyText, title, meta, canonical, jsonLd, DIST } from "./helpers/dist.js";
import { isDraft } from "../src/data/answers/index.js";
import { citesOf, passageKey } from "../src/lib/answer-passages.js";

const route = "/questions/personal-data-breach";
const html = readPage(route);
const text = bodyText(html || "");
const squash = (s) => s.replace(/\s+/g, " ");

describe("ac3: the answer is complete without a script", () => {
  it("has one main heading and the five sections, in order", () => {
    expect(html.match(/<h1[\s>]/g)).toHaveLength(1);
    let at = -1;
    for (const s of record.sections) {
      const i = text.indexOf(s.heading, at + 1);
      expect(i, s.heading).toBeGreaterThan(at);
      at = i;
    }
  });
  it("says every sentence of the record", () => {
    for (const s of record.sections) for (const b of s.blocks) {
      for (const part of b.items || (b.text ? [b] : [])) {
        expect(text).toContain(part.text);
        if (part.strong) expect(text).toContain(part.strong);
      }
    }
  });
  it("shows every cited passage whole, each label linking to its own", () => {
    for (const key of new Set(citesOf(record).map(passageKey))) expect(text, key).toContain(squash(passages[key]));
    const links = [...html.matchAll(/<a class="law-cite"[^>]* href="#([^"]+)"/g)].map((m) => m[1]);
    expect(links).toHaveLength(citesOf(record).length);
    for (const id of links) expect(html, id).toContain(`id="${id}"`);
    expect(html).toMatch(/<details open/);
    expect(html).not.toContain('role="button"');
  });
  it("says what it is not, and when it applies", () => {
    expect(text).toContain("It is not legal advice.");
    expect(text).toContain("This answer covers only the Digital Personal Data Protection Act, 2023 and its Rules.");
    expect(text).toContain("When this applies. The two Rules behind this answer, Rule 7 and Rule 14,");
    expect(text).toContain("You cannot use all of these steps yet. Section 13, Rule 14, Section 27, Section 28, Section 33 and Section 34 apply from 13 May 2027.");
  });
});

describe("ac12: the page's own styles reach it", () => {
  it("styles every class the answer page uses", () => {
    const css = fs.readdirSync(path.join(DIST, "assets")).filter((f) => f.endsWith(".css")).map((f) => fs.readFileSync(path.join(DIST, "assets", f), "utf8")).join("");
    const main = /<main[\s\S]*<\/main>/.exec(html)[0];
    const used = new Set([...main.matchAll(/class="([^"]+)"/g)].flatMap((m) => m[1].split(" ")));
    const front = /<main[\s\S]*<\/main>/.exec(readPage("/"))[0];
    for (const m of front.matchAll(/class="([^"]+)"/g)) for (const c of m[1].split(" ")) used.add(c);
    const bare = [...used].filter((c) => !new RegExp(`\\.${c}(?![\\w-])`).test(css));
    // Wrappers that need no rule of their own.
    expect(bare.filter((c) => !["question", "answer-block"].includes(c))).toEqual([]);
  });
});

describe("ac6: a draft says so, and is not listed", () => {
  const draft = isDraft(record.slug);
  const sitemap = fs.readFileSync(path.join(DIST, "sitemap.xml"), "utf8");
  it("has exactly one robots tag, which fits its approval", () => {
    const robots = html.match(/<meta name="robots"[^>]*>/g);
    expect(robots).toHaveLength(1);
    if (draft) expect(robots[0]).toContain('content="noindex"');
    else expect(robots[0]).toContain("index, follow");
  });
  it("marks itself, and is in the sitemap only once approved", () => {
    expect(text.includes("Draft wording.")).toBe(draft);
    expect(sitemap.includes(`https://dpdpa.wiki${route}<`)).toBe(!draft);
  });
});

describe("ac11: its own page details", () => {
  it("title, description, address and breadcrumb", () => {
    expect(title(html)).toBe("What happens if my personal data is breached? | DPDPA Wiki");
    expect(meta(html, "description")).toMatch(/^If a breach affects you, the organisation responsible/);
    expect(canonical(html)).toBe(`https://dpdpa.wiki${route}`);
    expect(jsonLd(html).some((j) => j["@type"] === "BreadcrumbList")).toBe(true);
  });
});
