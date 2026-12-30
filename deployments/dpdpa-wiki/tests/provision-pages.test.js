import { describe, it, expect } from "vitest";
import { readPage, bodyText } from "./helpers/dist.js";
import {
  listProvisions, getProvision, provisionRoutes, routeFor, getByRoute, labelFor,
  formatDate, isInForce, clauseLines, commencement, termsUsedBy, listGlossary
} from "../src/lib/law.js";
import { readerFor } from "../src/lib/reader.js";
import { builtRoutes } from "./helpers/dist.js";
import situations from "../src/data/law/situations.json";

const collapse = (s) => String(s).replace(/\s+/g, " ").trim();
const by = Object.fromEntries(listProvisions().map((p) => [p.label, p]));

describe("law.js helpers (T4)", () => {
  it("knows all 75 provisions and their routes", () => {
    expect(listProvisions()).toHaveLength(75);
    expect(provisionRoutes()).toHaveLength(75);
    expect(new Set(provisionRoutes()).size).toBe(75);
    expect(routeFor("S6")).toBe("/act/section-6");
    expect(routeFor("ACT-SCHEDULE")).toBe("/act/schedule");
    expect(routeFor("R7")).toBe("/rules/rule-7");
    expect(routeFor("SCH-FIRST")).toBe("/rules/schedule-first");
    expect(getByRoute("/act/section-6/")).toBe(getProvision("S6"));
    expect(getByRoute("/rules/schedule-seventh").label).toBe("SCH-SEVENTH");
    expect(getByRoute("/act/section-99")).toBeNull();
  });

  it("maps display text back to labels", () => {
    expect(labelFor("Section 6")).toBe("S6");
    expect(labelFor("Section 6(4)")).toBe("S6");
    expect(labelFor("Rule 7")).toBe("R7");
    expect(labelFor("the Schedule")).toBe("ACT-SCHEDULE");
    expect(labelFor("First Schedule")).toBe("SCH-FIRST");
    expect(labelFor("Section 99")).toBeNull();
  });

  it("formats dates and judges legal force by date", () => {
    expect(formatDate("2027-05-13")).toBe("13 May 2027");
    expect(formatDate("2025-11-13")).toBe("13 November 2025");
    expect(isInForce(by.R7, new Date("2026-09-28"))).toBe(false);
    expect(isInForce(by.R7, new Date("2027-05-13T00:00:00Z"))).toBe(true);
    expect(isInForce(by.R1, new Date("2026-09-28"))).toBe(true);
    expect(isInForce({ in_force_from: null })).toBeNull();
    expect(commencement(by.R7, new Date("2026-09-28")).label).toBe("Applies from 13 May 2027");
    expect(commencement(by.R1, new Date("2026-09-28")).label).toBe("In force since 13 November 2025");
    expect(commencement({ in_force_from: null })).toBeNull();
  });

  it("splits sub-clauses onto their own lines without changing a character", () => {
    for (const p of listProvisions()) {
      const lines = clauseLines(p.text);
      expect(lines.map((l) => l.text).join(""), p.label).toBe(p.text);
    }
    const r7 = clauseLines(by.R7.text).map((l) => l.text.trim());
    expect(r7.some((l) => l.startsWith("(1) On becoming aware"))).toBe(true);
    expect(r7.some((l) => l.startsWith("(a) a description of the breach"))).toBe(true);
    expect(r7.some((l) => l.startsWith("(ii) the broad facts"))).toBe(true);
    // Cross-references inside a sentence stay inline.
    const s6 = clauseLines(by.S6.text).map((l) => l.text);
    expect(s6.some((l) => l.includes("referred in sub-section (1) which"))).toBe(true);
  });
});

describe("provision pages (T4)", () => {
  it("/act/section-6 carries the Section 6 text verbatim", () => {
    const html = readPage("/act/section-6");
    expect(html, "run `npm run build` first").toBeTruthy();
    const text = bodyText(html);
    expect(text).toContain(collapse(by.S6.text));
    expect(text).toContain("Section 6 — Consent");
    expect(text).toContain("Home › The Act › Section 6");
    expect(text).toContain(`Source: ${by.S6.source.document}, ${by.S6.source.notification}`);
    expect(text).toContain(`SHA-256 ${by.S6.source.sha256.slice(0, 12)}… — verified copy`);
    expect(html).toContain(`href="${by.S6.source.url}"`);
    expect(text).toMatch(/(Applies from|In force since) 13 May 2027\. Section 6\(9\) (applies from|has applied since) 13 November 2026\./);
    expect(text).toContain("Taught in Core Rules");
    expect(html).toContain('href="/act/section-5"');
    expect(html).toContain('href="/act/section-7"');
  });

  it("/rules/rule-7 says when it applies from", () => {
    const text = bodyText(readPage("/rules/rule-7"));
    expect(text).toContain("Applies from 13 May 2027");
    expect(text).toContain(collapse(by.R7.text));
    // Questions show only once reviewed (wiki v2, AC8); none are cleared yet.
    expect(readerFor("R7").questions).toEqual([]);
    expect(text).not.toContain("Questions it answers");
  });

  it("a rule already in force says so", () => {
    expect(bodyText(readPage("/rules/rule-1"))).toContain("In force since 13 November 2025");
  });

  it("/act/schedule lists the 7 penalty rows", () => {
    const html = readPage("/act/schedule");
    const text = bodyText(html);
    expect((html.match(/<tr>/g) || []).length).toBe(8); // header + 7 rows
    expect(text).toContain("two hundred and fifty crore");
    for (const r of by["ACT-SCHEDULE"].rows) {
      expect(text).toContain(collapse(r.breach));
      expect(text).toContain(collapse(r.penalty));
    }
    expect(text).toContain(collapse(by["ACT-SCHEDULE"].text));
  });

  it("every one of the 75 routes is built with its gazette text", () => {
    for (const p of listProvisions()) {
      const html = readPage(routeFor(p));
      expect(html, routeFor(p)).toBeTruthy();
      const text = bodyText(html);
      expect(text, p.label).toContain(collapse(p.text));
      expect(text, p.label).toContain(p.title);
      expect(text, p.label).toContain(p.source.document);
      expect(text, p.label).toContain(p.source.notification);
      if (p.in_force_by_part) for (const x of p.in_force_parts) expect(text, p.label).toMatch(new RegExp(`(applies? from|ha(s|ve) applied since) ${formatDate(x.from)}`));
      else expect(text, p.label).toMatch(new RegExp(`(Applies from|In force since) ${formatDate(p.in_force_from)}`));
    }
  });

  it("no provision page shows a pending note (wiki v2, AC9, E9)", () => {
    for (const p of listProvisions()) {
      const text = bodyText(readPage(routeFor(p)));
      expect(text, p.label).not.toContain("note pending");
      if (p.note === null) expect(text, p.label).not.toContain("Plain-language note");
    }
  });

  it("/act and /rules link to every child route", () => {
    const act = readPage("/act");
    const rules = readPage("/rules");
    expect(act).toBeTruthy();
    expect(rules).toBeTruthy();
    for (const p of listProvisions()) {
      const index = p.kind === "section" || p.kind === "act-schedule" ? act : rules;
      expect(index, routeFor(p)).toContain(`href="${routeFor(p)}"`);
    }
    const actText = bodyText(act);
    for (const ch of ["Preliminary", "Obligations of Data Fiduciary", "Penalties and adjudication", "Miscellaneous"]) expect(actText).toContain(ch);
    expect(bodyText(rules)).toContain("Applies from 13 May 2027");
  });
});

describe("provision page panels (wiki v2: AC6, AC7, AC8)", () => {
  const s8 = readPage("/act/section-8");
  const unesc = (h) => h.replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&");
  const plain = (h) => collapse(unesc(h.replace(/<[^>]+>/g, " ")));

  it("S8 lists its defined terms, each with its definition verbatim (E6)", () => {
    const terms = termsUsedBy(getProvision("S8")).map((g) => g.term);
    for (const t of ["Data Fiduciary", "Data Principal", "Data Processor", "personal data breach", "specified purpose"]) {
      expect(terms).toContain(t);
    }
    const panel = unesc(/<section class="law-terms"[\s\S]*?<\/section>/.exec(s8)?.[0] || "");
    for (const g of termsUsedBy(getProvision("S8"))) {
      expect(panel).toContain(g.term);
      expect(collapse(panel)).toContain(collapse(g.definition).slice(0, 60));
    }
  });

  it("longer terms win and words inside other words do not match (E6)", () => {
    const fake = { label: "X", text: "the onboarding Boardroom; a personal data breach occurred; the Board met." };
    const terms = termsUsedBy(fake).map((g) => g.term);
    expect(terms).toEqual(["personal data breach", "Board"]);
  });

  it("leaves a provision's own definitions out and shows no panel when no term is used", () => {
    expect(termsUsedBy(getProvision("S2"))).toEqual([]);
    expect(termsUsedBy({ label: "X", text: "Nothing defined here at all." })).toEqual([]);
    expect(readPage(routeFor("S2"))).not.toContain('class="law-terms"');
  });

  it("S8 reads with R7, R13 and R6, in plain words with no counts (E7, preview pass)", () => {
    const panel = /<section class="law-readwith"[\s\S]*?<\/section>/.exec(s8)?.[0] || "";
    const order = [...panel.matchAll(/href="(\/rules\/rule-\d+)"/g)].map((m) => m[1]);
    expect(order).toEqual(["/rules/rule-7", "/rules/rule-13", "/rules/rule-6"]);
    expect(plain(panel)).toContain("Provisions most often cited together with this one");
    expect(plain(panel)).not.toMatch(/cited together in \d+|draft answers/);
  });

  it("a provision with no read-with pair shows no read-with panel (E7)", () => {
    const none = listProvisions().find((p) => readerFor(p.label) && !readerFor(p.label).read_with.length);
    if (none) expect(readPage(routeFor(none))).not.toContain('class="law-readwith"');
    const unread = listProvisions().find((p) => !readerFor(p.label));
    expect(unread).toBeTruthy();
    const html = readPage(routeFor(unread));
    expect(html).not.toContain('class="law-readwith"');
    expect(html).not.toContain('class="law-questions"');
  });

  it("S8 shows no question panel while no question is reviewed (E8)", () => {
    expect(readerFor("S8").questions).toEqual([]);
    expect(s8).not.toContain('class="law-questions"');
  });

  it("no built page calls the draft answers checked (round-1 F4)", () => {
    for (const r of builtRoutes()) expect(readPage(r), r).not.toMatch(/checked answers?/i);
  });

  it("no built page shows any old question tag (E8)", () => {
    const old = new Set();
    for (const p of listProvisions()) for (const q of p.questions || []) old.add(q.question);
    // A tag that is also a checked answer's title may appear legitimately (a situation, a reader panel).
    const checked = new Set([
      ...listProvisions().flatMap((p) => readerFor(p.label)?.questions || []),
      ...situations.situations.map((x) => x.question),
    ]);
    const onlyOld = [...old].filter((q) => !checked.has(q));
    const s7breach = getProvision("S7").questions.map((q) => q.question).find((q) => /breach/i.test(q));
    expect(s7breach).toBeTruthy();
    for (const route of builtRoutes()) {
      const html = unesc(readPage(route) || "");
      for (const q of onlyOld) expect(html.includes(q), `${route}: ${q}`).toBe(false);
    }
  });
});
