import { describe, it, expect } from "vitest";
import { readPage, jsonLd } from "./helpers/dist.js";
import situationsDoc from "../src/data/law/situations.json";
import { getProvision, displayLabel, routeFor, commencement } from "../src/lib/law.js";
import { ruleStartDates, daysUntil } from "../src/lib/when.js";
import { unitText } from "../src/lib/units.js";

const WORKSPACE = ["/today", "/knowledge", "/actions", "/factory", "/ask", "/admin", "/bible", "/workspace"];

describe("home page (T18, AC9)", () => {
  const html = readPage("/");

  it("leads with situations and keeps the course and the Act one step away", () => {
    expect(html).toContain('href="/learn/what-is-dpdpa"');
    const hero = /<section class="hero">([\s\S]*?)<\/section>\s*<section class="when"/.exec(html)?.[1] || "";
    expect(hero).toContain("Tell us what happened.");
    expect(hero).toContain('href="/learn/what-is-dpdpa"');
    expect(hero).toContain('href="/act"');
    for (const slug of ["what-is-dpdpa", "core-rules", "peoples-rights", "special-cases", "enforcement", "in-your-business"]) {
      expect(html).toContain(`href="/learn/${slug}"`);
    }
  });

  it("links only to public destinations", () => {
    for (const m of html.matchAll(/(?:href|to)="([^"]*)"/g)) {
      const href = m[1].split("#")[0];
      for (const w of WORKSPACE) expect(href === w || href.startsWith(w + "/"), href).toBe(false);
    }
    expect(html).not.toContain("assess-opt");
    expect(html).toContain('href="https://saralprivacy.com/assessment"');
    expect(html).toContain('id="assessment"');
  });

  it("every FAQ answer cites a provision page", () => {
    const items = [...html.matchAll(/<article class="faq-item">([\s\S]*?)<\/article>/g)];
    expect(items.length).toBeGreaterThanOrEqual(6);
    for (const [, body] of items) expect(body).toMatch(/href="\/(act|rules)\//);
    const faq = jsonLd(html).find((j) => j["@type"] === "FAQPage");
    expect(faq.mainEntity.length).toBe(items.length);
  });

  it("has no SearchAction while Ask is hidden", () => {
    expect(html).not.toContain("SearchAction");
  });
});

const unesc = (h) => h.replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&");
const sectionOf = (html, id) => {
  const m = new RegExp(`<section id="sit-${id}"[\\s\\S]*?</section>`).exec(html);
  return m ? unesc(m[0]) : "";
};

describe("situations on the home page (wiki v2: AC1, AC4)", () => {
  const html = readPage("/");
  const buildDay = new Date(`${__BUILD_DAY__}T00:00:00Z`);

  it("prerenders every situation with its lines, links and start dates (E1)", () => {
    expect(situationsDoc.situations).toHaveLength(5);
    for (const s of situationsDoc.situations) {
      const sec = sectionOf(html, s.id);
      expect(sec, s.id).not.toBe("");
      expect(sec).not.toMatch(/\shidden(=|\s|>)/);
      expect(sec).toContain(s.label);
      for (const l of s.lines) {
        const p = getProvision(l.provision);
        expect(sec).toContain(`href="${routeFor(p)}"`);
        expect(sec).toContain(`${displayLabel(p)}(${l.unit})`);
        // The whole sub-section, start to end, from the law file.
        const flat = sec.replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'").replace(/&amp;/g, "&").replace(/\s+/g, " ");
        expect(flat).toContain(unitText(p.text, l.unit));
      }
    }
    for (const s of situationsDoc.situations) expect(html).toContain(`href="#sit-${s.id}"`);
  });

  it("shows each line's start date exactly as the provision page does (E4)", () => {
    for (const s of situationsDoc.situations) {
      const sec = sectionOf(html, s.id);
      for (const l of s.lines) {
        const badge = commencement(getProvision(l.provision), buildDay);
        if (badge) expect(sec, `${s.id} ${l.provision}`).toContain(badge.label);
      }
    }
  });
});

describe("what applies when (wiki v2: AC11)", () => {
  it("lists the three Rule start dates with status and days to go on 22 Dec 2026 (E11)", () => {
    const today = new Date("2026-12-22T06:00:00Z");
    const d = ruleStartDates(today);
    expect(d.map((x) => [x.iso, x.inForce])).toEqual([
      ["2025-11-13", true], ["2026-11-13", true], ["2027-05-13", false],
    ]);
    expect(d[2].days).toBe(142);
    expect(d[1].items.map((p) => p.label)).toEqual(["R4", "SCH-FIRST"]);
    for (const x of d) for (const p of x.items) expect(["rule", "rules-schedule"]).toContain(p.kind);
  });

  it("counts days on the Indian calendar", () => {
    expect(daysUntil("2027-05-13", new Date("2027-05-12T19:00:00Z"))).toBe(0);
    expect(daysUntil("2027-05-13", new Date("2027-05-12T18:00:00Z"))).toBe(1);
  });

  it("renders the band on the home page with every date", () => {
    const html = readPage("/");
    const band = /<section class="when"[\s\S]*?<\/section>/.exec(html)?.[0] || "";
    for (const date of ["13 November 2025", "13 November 2026", "13 May 2027"]) expect(band).toContain(date);
  });
});

describe("unsupported claims are gone (wiki v2: AC12)", () => {
  it("has no penalty amount in a card and no bi-temporal claim (E12)", () => {
    const html = readPage("/");
    const cards = [...html.matchAll(/<a[^>]*class="resource"[\s\S]*?<\/a>/g)].map((m) => m[0]);
    expect(cards.length).toBeGreaterThan(0);
    for (const c of cards) expect(c).not.toContain("₹");
    expect(html).not.toContain("Bi-temporal");
    expect(html).not.toContain("see what applied when");
  });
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
