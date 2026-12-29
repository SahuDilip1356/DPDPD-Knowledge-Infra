/* /for-organisations: everything the front page offered organisations, moved
   whole (specs/plain-answers, AC2, AC11; E2, E11). */
import { describe, it, expect } from "vitest";
import { readPage, bodyText, jsonLd, title, meta } from "./helpers/dist.js";
import baseline from "./baselines/front-page.json";
import situationsDoc from "../src/data/law/situations.json";
import { PRIVACY } from "../src/data/privacyNotice.js";
import { getProvision, displayLabel, routeFor, commencement, listProvisions, formatDate } from "../src/lib/law.js";
import { unitText } from "../src/lib/units.js";

const WORKSPACE = ["/today", "/knowledge", "/actions", "/factory", "/ask", "/admin", "/bible", "/workspace"];

describe("the organisations page keeps the old front page's promises (T18, AC9)", () => {
  const html = readPage("/for-organisations");

  it("leads with situations and keeps the course and the Act one step away", () => {
    expect(html).toContain('href="/learn/what-is-dpdpa"');
    const hero = /<section class="hero">([\s\S]*?)<\/section>\s*<section class="pub-section"/.exec(html)?.[1] || "";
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

describe("situations on the organisations page (wiki v2: AC1, AC4)", () => {
  const html = readPage("/for-organisations");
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
        const badge = commencement(getProvision(l.provision), buildDay, l.unit);
        expect(badge, l.provision).toBeTruthy();
        expect(sec, `${s.id} ${l.provision}`).toContain(badge.label);
      }
    }
  });
});

describe("ac2: nothing from the old front page is lost", () => {
  const text = bodyText(readPage("/for-organisations"));
  // The start-dates band stayed on the front page. A badge may since have
  // moved from "Applies from" to "In force since", so compare without it.
  const band = new Set(["What applies when", ...listProvisions().map((p) => `${displayLabel(p)} ${p.title}`)]);
  const inBand = (b) => band.has(b) || /^The Rules start in steps/.test(b) || /· (in force|\d+ days? to go)/.test(b);
  const bare = (s) => s.replace(/(Applies from|In force since) /g, "");
  // Replaced once the Act's dates were confirmed (evals-complaints.md, D5).
  const NOW = [
    ["The Act's own start dates are still being checked against the notification, so its sections carry no date here.", "The date beside each line is when that section or Rule starts."],
    // Approved 2026-12-29 (evals-complaints.md, C9, C14, C15 and C18).
    ["with the section beside every line and, for the Rules, the date each applies from.", "with the section or Rule beside every line and the date it applies from."],
    [/^It applies to anyone/, "From 13 May 2027, it applies to anyone"],
    [/^Failing to take reasonable/, "From 13 May 2027, failing to take reasonable"],
    [/^It must describe the personal/, "From 13 May 2027, it must describe the personal"],
    [/^A class the Central/, "From 13 May 2027, a class the Central"],
    [/^Anyone under 18 is a child\. .*/, "Anyone under 18 is a child. From 13 May 2027, verifiable consent from a parent or lawful guardian is required before processing. From the same date, tracking, behavioural monitoring and targeted advertising directed at children are prohibited, though the Government may exempt certain classes of Data Fiduciary."],
    [/^Only Significant Data Fiduciaries must.*/, "Only if you are a Significant Data Fiduciary, and only from 13 May 2027. The officer has to be based in India and answerable to the board of directors or equivalent. From the same date, every Data Fiduciary must publish the contact details of someone able to answer questions about processing."],
    [/^A Data Principal can obtain/, "From 13 May 2027, a Data Principal can obtain"]
  ];
  const now = (b) => NOW.reduce((s, [from, to]) => s.replace(from, to), b);
  it("carries every other block, word for word", () => {
    const kept = baseline.blocks.filter((b) => !inBand(b)).map(now);
    expect(kept.length).toBeGreaterThan(70);
    expect(kept.filter((b) => !bare(text).includes(bare(b)))).toEqual([]);
  });
  it("keeps every Rule and Schedule under its start date, on the Act page", () => {
    const html = /<section class="when"[\s\S]*?<\/section>/.exec(readPage("/act"))[0];
    const steps = [...html.matchAll(/<h3 class="when-date">([^<]*)<\/h3>([\s\S]*?)<\/ul>/g)].map((m) => ({ date: m[1], html: m[2] }));
    const dated = listProvisions().filter((p) => /^rule/.test(p.kind) && p.in_force_from);
    expect(dated.filter((p) => p.kind === "rules-schedule")).toHaveLength(7);
    for (const p of dated) {
      const step = steps.find((s) => s.date === formatDate(p.in_force_from));
      expect(step?.html, p.label).toContain(`href="${routeFor(p)}"`);
      expect(step.html, p.label).toContain(`>${displayLabel(p)}</a>`);
      expect(step.html.replace(/<[^>]+>/g, ""), p.label).not.toContain(`${displayLabel(p)} ${displayLabel(p)}`);
    }
  });
  it("carries the form's privacy notice", () => {
    expect(text).toContain(PRIVACY.formNotice.lead);
  });
});

describe("ac11: the common questions' data is on this page only", () => {
  it("has one FAQPage here and none on the front page", () => {
    const faqs = (r) => jsonLd(readPage(r)).filter((j) => j["@type"] === "FAQPage").length;
    expect([faqs("/for-organisations"), faqs("/")]).toEqual([1, 0]);
  });
  it("has its own title and description", () => {
    expect(title(readPage("/for-organisations"))).not.toBe(title(readPage("/")));
    expect(meta(readPage("/for-organisations"), "description")).not.toBe(meta(readPage("/"), "description"));
  });
});

describe("unsupported claims stay gone (wiki v2: AC12)", () => {
  it("has no penalty amount in a card and no bi-temporal claim", () => {
    const html = readPage("/for-organisations");
    const cards = [...html.matchAll(/<a[^>]*class="resource"[\s\S]*?<\/a>/g)].map((m) => m[0]);
    expect(cards.length).toBeGreaterThan(0);
    for (const c of cards) expect(c).not.toContain("₹");
    for (const h of [html, readPage("/")]) for (const gone of ["Bi-temporal", "see what applied when"]) expect(h).not.toContain(gone);
  });
});
