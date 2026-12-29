import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { ROOT, readPage, builtRoutes, bodyText } from "./helpers/dist.js";
import { listProvisions, getProvision, commencement, routeFor, displayLabel, formatDate } from "../src/lib/law.js";
import { statusLines, passageStatus, wholePassageStatus } from "../src/lib/answers.js";
import { startOf } from "../src/lib/dates.js";
import { linkCitations } from "../src/lib/module-build.js";
import { citesOf } from "../src/lib/answer-passages.js";
import { find } from "../src/lib/search.js";
import { ANSWERS } from "../src/data/answers";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import LawPanel from "../src/components/law/LawPanel";
import { approvalOf } from "../scripts/check-answer-approval.mjs";

const at = (day) => new Date(`${day}T06:00:00Z`);
const NOV25 = "2025-11-13", NOV26 = "2026-11-13", MAY27 = "2027-05-13";
const ACT = listProvisions().filter((p) => p.kind === "section" || p.kind === "act-schedule");
const label = (l, day, unit) => commencement(getProvision(l), at(day), unit)?.label;

// evals-complaints.md, D1. Typed from G.S.R. 843(E), not read from the law file.
describe("d1: the Act's start dates", () => {
  const early = [1, 2, 18, 19, 20, 21, 22, 23, 24, 25, 26, 35, 38, 39, 40, 41, 42, 43, 44];
  it("every section and the Schedule carries its Gazette date", () => {
    expect(ACT).toHaveLength(45);
    for (const p of ACT) expect(p.in_force_from, p.label).toBe(early.includes(p.number) ? NOV25 : MAY27);
  });
  it("says where the dates come from", () => {
    const { meta } = JSON.parse(fs.readFileSync(path.join(ROOT, "src/data/law/provisions.json"), "utf8"));
    expect(meta.act_commencement).toMatchObject({ notification: "G.S.R. 843(E), 13 November 2025", url: expect.stringMatching(/^https:\/\/www\.meity\.gov\.in\//) });
  });
});

describe("d2: sections whose parts start on different days", () => {
  it.each([
    ["S1", "2026-12-29", "Section 1(2) has applied since 13 November 2025."],
    ["S6", "2026-11-12", "Applies from 13 May 2027. Section 6(9) applies from 13 November 2026."],
    ["S6", NOV26, "Applies from 13 May 2027. Section 6(9) has applied since 13 November 2026."],
    ["S6", MAY27, "In force since 13 May 2027. Section 6(9) has applied since 13 November 2026."],
    ["S27", "2026-11-12", "Applies from 13 May 2027. Section 27(1)(d) applies from 13 November 2026."],
    ["S27", MAY27, "In force since 13 May 2027. Section 27(1)(d) has applied since 13 November 2026."],
    ["S44", "2027-05-12", "Section 44(1) and (3) have applied since 13 November 2025. Section 44(2) applies from 13 May 2027."],
    ["S44", MAY27, "Section 44(1) and (3) have applied since 13 November 2025. Section 44(2) has applied since 13 May 2027."],
    ["S13", "2027-05-12", "Applies from 13 May 2027"],
    ["S18", "2027-05-12", "In force since 13 November 2025"]
  ])("%s on %s", (l, day, said) => expect(label(l, day)).toBe(said));

  it("gives a cited part its own date, everywhere a part is cited", () => {
    const day = "2026-12-29";
    expect(label("S6", day, "1")).toBe("Applies from 13 May 2027");
    expect(label("S6", day, "9")).toBe("In force since 13 November 2026");
    expect(label("S44", day, "2")).toBe("Applies from 13 May 2027");
    const says = (provision, unit, clause) => passageStatus(getProvision(provision), at(day), { provision, unit, clause });
    expect(says("S6", "4")).toBe("Applies from 13 May 2027.");
    expect(says("S6", "9")).toBe("In force since 13 November 2026.");
    expect(says("S27", "1", "b")).toBe("Applies from 13 May 2027.");
    expect(says("S27", "1", "d")).toBe("In force since 13 November 2026.");
    expect(says("S44", "2")).toBe("Applies from 13 May 2027.");
    const course = (text) => linkCitations(text, { getProvision, onDate: at(day) });
    expect(course("Section 6(9)")).not.toContain("applies from");
    expect(course("Section 6(4)")).toContain("applies from 13 May 2027");
    expect(course("Section 44(2)(a)")).toContain("applies from 13 May 2027");
    expect(course("Section 44(3)")).not.toContain("applies from");
    // One date would be wrong for a passage whose parts start on different days.
    for (const t of ["Section 6", "Section 27", "Section 27(1)", "Section 44", "Section 1"]) expect(course(t), t).not.toContain("applies from");
    expect(course("Section 27(2)")).toContain("applies from 13 May 2027");
    expect(course("Section 44(3) and later Section 44(2)")).toContain("applies from 13 May 2027");
  });

  it("refuses one date for a passage whose parts start on different days", () => {
    for (const cite of [{ provision: "S1" }, { provision: "S6" }, { provision: "S27", unit: "1" }, { provision: "S44" }]) {
      expect(() => passageStatus(getProvision(cite.provision), at("2026-12-29"), cite), JSON.stringify(cite)).toThrow(/name the part/);
    }
  });
  // Approved 2026-12-29 (evals-complaints.md, M3).
  it("gives a passage shown whole the date of each part, whichever clause is cited", () => {
    const says = (provision, unit, clause, day) => wholePassageStatus(getProvision(provision), at(day), { provision, unit, clause });
    for (const clause of ["a", "b", "d", undefined]) {
      expect(says("S27", "1", clause, "2026-11-12")).toBe("Applies from 13 May 2027. Section 27(1)(d) applies from 13 November 2026.");
      expect(says("S27", "1", clause, NOV26)).toBe("Applies from 13 May 2027. Section 27(1)(d) has applied since 13 November 2026.");
      expect(says("S27", "1", clause, MAY27)).toBe("In force since 13 May 2027. Section 27(1)(d) has applied since 13 November 2026.");
    }
    expect(says("S27", "2", undefined, NOV26)).toBe("Applies from 13 May 2027.");
    expect(says("S6", "4", undefined, NOV26)).toBe("Applies from 13 May 2027.");
    expect(says("S6", "9", undefined, NOV26)).toBe("In force since 13 November 2026.");
    expect(says("S6", undefined, undefined, NOV26)).toBe("Applies from 13 May 2027. Section 6(9) has applied since 13 November 2026.");
    expect(says("S44", undefined, undefined, NOV26)).toBe("Section 44(1) and (3) have applied since 13 November 2025. Section 44(2) applies from 13 May 2027.");
  });
  it("gives a phone, which shows only the quoted clause, that clause's date alone", () => {
    const cite = citesOf(ANSWERS[0]).find((c) => c.provision === "S27" && c.unit === "1");
    const meta = (narrow) => /<p class="law-panel-meta">(.*?)<\/p>/.exec(renderToStaticMarkup(createElement(MemoryRouter, null,
      createElement(LawPanel, { cite, narrow, today: at("2026-12-29") }))))[1].replace(/<[^>]+>/g, "");
    expect(meta(true)).toMatch(/Applies from 13 May 2027\.$/);
    expect(meta(false)).toMatch(/Applies from 13 May 2027\. Section 27\(1\)\(d\) has applied since 13 November 2026\.$/);
  });
  it("shows both dates beside every whole Section 27(1) on the built answers", () => {
    let seen = 0;
    for (const a of ANSWERS) for (const m of readPage(`/questions/${a.slug}`).matchAll(/<article class="passage" id="law-S27-1"[\s\S]*?<p class="passage-meta">([\s\S]*?)<\/p>/g)) {
      seen += 1;
      expect(m[1].replace(/<[^>]+>/g, ""), a.slug).toMatch(/13 May 2027\. Section 27\(1\)\(d\) (applies from|has applied since) 13 November 2026\.$/);
    }
    expect(seen).toBe(ANSWERS.filter((a) => JSON.stringify(a).match(/"provision":"S27","unit":"1"/)).length);
    expect(seen).toBeGreaterThan(3);
  });
  it("gives no date to a part the notification does not name: Section 1(1)", () => {
    const s1 = getProvision("S1");
    expect(startOf(s1, { unit: "1" })).toBeFalsy();
    expect(passageStatus(s1, at("2026-12-29"), { provision: "S1", unit: "1" })).not.toMatch(/2025|In force/);
    expect(commencement(s1, at("2026-12-29"), "1")?.label || "").not.toMatch(/2025|In force/);
    expect(startOf(s1, { unit: "2" })).toBe(NOV25);
    expect(startOf(getProvision("S44"), { unit: "2" })).toBe(MAY27);
    expect(startOf(getProvision("S6"), { unit: "4" })).toBe(MAY27);
  });
  it("marks a section as started only when all of it has", () => {
    expect(commencement(getProvision("S44"), at("2027-05-12")).status).toBe("future");
    expect(commencement(getProvision("S44"), at(MAY27)).status).toBe("in-force");
    expect(commencement(getProvision("S1"), at("2026-12-29")).status).toBe("in-force");
  });

  it("refuses one date note for parts of a section that start on different days", () => {
    const cites = [{ provision: "S6", unit: "4" }, { provision: "S6", unit: "9" }, { provision: "R8" }, { provision: "R14" }];
    const record = { sections: [{ blocks: [{ kind: "paragraph", text: "x", cites }] }] };
    expect(() => statusLines({ kind: "answer", record, today: at("2026-12-29"), lookup: getProvision, name: displayLabel })).toThrow(/Section 6|S6/);
  });

  it("shows on the section's own page", () => {
    for (const l of ["S1", "S6", "S27", "S44"]) {
      const said = [NOV25, NOV26, MAY27].map((d) => label(l, d));
      expect(said.some((s) => bodyText(readPage(routeFor(getProvision(l)))).includes(s)), l).toBe(true);
    }
  });
  it("shows in search", () => {
    expect(find("section 44", at("2026-12-29"))[0].note).toBe(label("S44", "2026-12-29"));
    expect(find("section 13", at("2026-12-29"))[0].note).toBe("Applies from 13 May 2027");
  });
});

describe("d3: the live answers", () => {
  it("keep their approvals", () => { for (const a of ANSWERS) expect(approvalOf(a), a.slug).toBeNull(); });
  const lines = (slug, kind, day) => {
    const record = ANSWERS.find((a) => a.slug === slug);
    const section = record.sections.find((s) => s.blocks.some((b) => b.status === kind));
    return statusLines({ kind, record, section, today: at(day), lookup: getProvision, name: displayLabel }).join(" ");
  };
  it("name each section's date before and after", () => {
    expect(lines("delete-my-data", "answer", "2027-05-12")).toBe("The two Rules behind this answer, Rule 8 and Rule 14, apply from 13 May 2027. On 12 May 2027 they are not in force yet. Section 2 has applied since 13 November 2025. Section 3, Section 4, Section 6, Section 7, Section 8, Section 12, Section 13, Section 15, Section 17, Section 27 and Section 28 apply from 13 May 2027.");
    expect(lines("delete-my-data", "steps", "2027-05-12")).toBe("You cannot use these steps yet. Section 13, Rule 14, Section 27 and Section 28 apply from 13 May 2027.");
    const stepped = ANSWERS.filter((a) => a.sections.some((x) => x.blocks.some((b) => b.status === "steps")));
    expect(stepped.length).toBeGreaterThan(3);
    for (const a of stepped) expect(lines(a.slug, "steps", MAY27), a.slug).toBe("");
  });
});

describe("d4, d5: what the built pages say", () => {
  const OLD = /still (being )?check(ed|ing)|not yet confirmed|being checked against|carry no date|show no date/i;
  it("no page says the Act's dates are unconfirmed", () => {
    expect(builtRoutes().length).toBeGreaterThan(130);
    for (const r of builtRoutes()) expect(bodyText(readPage(r)), r).not.toMatch(OLD);
  });
  it("says the two approved sentences", () => {
    const band = "The Rules start in three steps. The sections of the Act start on the same three dates. Each section's page shows its own.";
    expect(bodyText(readPage("/"))).toContain(band);
    expect(bodyText(readPage("/act"))).toContain(band);
    expect(bodyText(readPage("/for-organisations"))).toContain("The date beside each line is when that section or Rule starts. Not legal advice.");
  });
  it("is true: the Act and the Rules start on the same three dates", () => {
    const days = (kinds) => [...new Set(listProvisions().filter((p) => kinds.includes(p.kind)).flatMap((p) => [p.in_force_from, ...(p.in_force_parts || []).map((x) => x.from)]))].sort();
    expect(days(["section", "act-schedule"])).toEqual([NOV25, NOV26, MAY27]);
    expect(days(["rule", "rules-schedule"])).toEqual([NOV25, NOV26, MAY27]);
    for (const d of [NOV25, NOV26, MAY27]) expect(bodyText(readPage("/"))).toContain(formatDate(d));
  });
});
