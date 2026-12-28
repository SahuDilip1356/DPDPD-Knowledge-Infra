/* The front page (specs/plain-answers, AC1; E1). What it offered organisations
   is tested in organisations.test.js. */
import { describe, it, expect } from "vitest";
import { readPage, bodyText, title } from "./helpers/dist.js";
import record from "../src/data/answers/personal-data-breach.json";
import passages from "../src/data/answers/passages.json";
import { ruleStartDates } from "../src/lib/when.js";
import { isDraft } from "../src/data/answers/index.js";
import { oldLinkTarget } from "../src/lib/old-links.js";

const html = readPage("/");
const text = bodyText(html);

describe("ac1: the front page starts with a question", () => {
  it("has one main heading, then the search box, before any script runs", () => {
    expect(html.match(/<h1[\s>]/g)).toHaveLength(1);
    expect(html).toMatch(/<h1[^>]*>Know what the law says about your data<\/h1>/);
    expect(html).toMatch(/<form[^>]*role="search"[^>]*action="\/act"/);
    expect(html.indexOf("<h1")).toBeLessThan(html.indexOf('type="search"'));
    expect(title(html)).toMatch(/DPDPA Wiki/);
  });
  it("lists six questions: three answered, three naming the section they open", () => {
    const list = /<ul class="home-questions">([\s\S]*?)<\/ul>/.exec(html)[1];
    const links = [...list.matchAll(/href="([^"]+)"/g)].map((m) => m[1]);
    expect(links).toEqual(["/questions/personal-data-breach", "/questions/delete-my-data", "/questions/take-back-consent", "/act/section-11", "/act/section-9", "/act/section-13"]);
    expect(list.match(/Answered in plain words/g)).toHaveLength(3);
    for (const n of [11, 9, 13]) expect(bodyText(`<body>${list}</body>`)).toContain(`Opens Section ${n} in the law’s words`);
  });
  it("shows a sample taken from the approved answer, with the law beside it", () => {
    expect(record.sections[0].blocks[0].text).toContain("If a breach affects you, the organisation responsible for your data must tell you and the Data Protection Board of India, unless an exemption applies.");
    expect(text).toContain("Every answer shows its source If a breach affects you, the organisation responsible for your data must tell you and the Data Protection Board of India, unless an exemption applies.");
    expect(text).toContain(passages["S8(6)"]);
  });
  it("marks the sample as a draft until the answer is approved", () => {
    expect(text.includes("Draft wording.")).toBe(isDraft(record.slug));
  });
  it("has the dates, the law itself and the way in for organisations", () => {
    for (const h of ["What applies when", "Read the law itself", "If you run an organisation"]) expect(text).toContain(h);
    for (const to of ["/act", "/rules", "/glossary", "/for-organisations", "/learn"]) expect(html).toContain(`href="${to}"`);
  });
});

describe("ac7: the start dates, with no countdown", () => {
  it("groups the Rules by start date, with their status", () => {
    const d = ruleStartDates(new Date("2026-12-22T06:00:00Z"));
    expect(d.map((x) => [x.iso, x.inForce, x.rules])).toEqual([
      ["2025-11-13", true, "Rules 1, 2 and 17 to 21"],
      ["2026-11-13", true, "Rule 4"],
      ["2027-05-13", false, "Rules 3, 5 to 16, 22 and 23"]
    ]);
    expect(d[1].items.map((p) => p.label)).toEqual(["R4", "SCH-FIRST"]);
    expect(ruleStartDates(new Date("2027-05-12T18:31:00Z"))[2].inForce).toBe(true);
  });
  it("renders every date and counts no days", () => {
    const band = bodyText(`<body>${/<section class="when"[\s\S]*?<\/section>/.exec(html)[0]}</body>`);
    for (const s of ["13 November 2025", "13 November 2026", "13 May 2027", "in three steps"]) expect(band).toContain(s);
    expect(ruleStartDates(new Date())).toHaveLength(3);
    for (const page of ["/", "/questions/personal-data-breach", "/for-organisations"]) {
      expect(bodyText(readPage(page)), page).not.toMatch(/\b\d+ days? (to go|left|remaining|until)/i);
    }
    expect(band).not.toMatch(/\d+ days?\b/);
  });
});

describe("ac2: old front-page links are forwarded, and only those", () => {
  it.each([
    ["#sit-breach", "/for-organisations#sit-breach"], ["#sit-children", "/for-organisations#sit-children"],
    ["#assessment", "/for-organisations#assessment"], ["#checklist", "/for-organisations#checklist"],
    ["", null], ["#when", null], ["#main", null], ["#sit-", null], ["#sit-<b>", null], ["#checklist/../x", null], ["#sit-a//evil.example", null]
  ])("%s", (hash, to) => expect(oldLinkTarget(hash)).toBe(to));
});

describe("home hero under reduced motion (PR #29 Bugbot)", () => {
  it("keeps the light hero: no reduced-motion rule repaints .hero", async () => {
    const fs = await import("node:fs");
    const css = fs.readFileSync(new URL("../src/styles/home.css", import.meta.url), "utf8");
    const block = css.slice(css.indexOf("@media (prefers-reduced-motion: reduce)"));
    const body = block.slice(0, block.indexOf("\n}\n"));
    expect(body).not.toMatch(/(^|\s)\.hero\s*\{/);
  });
});
