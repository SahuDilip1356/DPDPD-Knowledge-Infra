/* Only approved wording is published (specs/plain-answers, AC6, E6). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { fingerprint, approvalOf, draftsAllowed } from "../scripts/check-answer-approval.mjs";
import { createElement } from "react";
import { renderToStaticMarkup, renderToString } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import LawPanel, { citeLabel, passageLabel, passageText } from "../src/components/law/LawPanel.jsx";
import { ANSWERS } from "../src/data/answers/index.js";
import { STATUS, passageStatus, statusLines, wholePassageStatus } from "../src/lib/answers.js";
import { citesOf, passageKey } from "../src/lib/answer-passages.js";
import { getProvision, displayLabel } from "../src/lib/law.js";
import { readPage } from "./helpers/dist.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const record = JSON.parse(fs.readFileSync(path.join(root, "src/data/answers/personal-data-breach.json"), "utf8"));
const draft = { ...record, approved: null };
const approved = { ...record, approved: { by: "Dilip Sahu", on: "2026-12-27", fingerprint: fingerprint(record) } };
const changed = structuredClone(approved);
changed.sections[0].blocks[0].text = changed.sections[0].blocks[0].text.replace("must tell", "should tell");
const recited = structuredClone(approved);
recited.sections[0].blocks[0].cites[0].unit = "5";

const run = (rec, env) => {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "appr-")), "personal-data-breach.json");
  fs.writeFileSync(file, JSON.stringify(rec));
  const clean = { ...process.env };
  delete clean.VERCEL_ENV; delete clean.ALLOW_DRAFT_ANSWERS;
  const r = spawnSync("node", ["scripts/check-answer-approval.mjs", "--file", file], { cwd: root, env: { ...clean, ...env }, encoding: "utf8" });
  return { ok: r.status === 0, err: r.stderr };
};

/** One day in each stretch between start dates, so every state a page can show is known. */
const DAYS = ["2025-01-01", "2026-01-01", "2027-01-01", "2100-01-01"].map((d) => new Date(`${d}T00:00:00Z`));

describe("ac6: a build is a release unless it says otherwise", () => {
  it("stops an unapproved answer when nothing is set, and on production", () => {
    for (const env of [{}, { VERCEL_ENV: "production" }, { VERCEL_ENV: "development" }, { VERCEL_ENV: "production", ALLOW_DRAFT_ANSWERS: "1" }]) {
      const r = run(draft, env);
      expect(r.ok, JSON.stringify(env)).toBe(false);
      expect(r.err).toMatch(/answer personal-data-breach: not approved/);
    }
  });
  it("stops one changed word and one changed citation", () => {
    expect(run(changed, {}).err).toMatch(/personal-data-breach: changed since approval/);
    expect(run(recited, {}).err).toMatch(/personal-data-breach: changed since approval/);
  });
  it("lets a preview build a draft", () => {
    expect(run(draft, { VERCEL_ENV: "preview" }).ok).toBe(true);
    expect(run(draft, { ALLOW_DRAFT_ANSWERS: "1" }).ok).toBe(true);
    expect(draftsAllowed({ ALLOW_DRAFT_ANSWERS: "0" })).toBe(false);
  });
  it("passes approved wording everywhere", () => {
    for (const env of [{}, { VERCEL_ENV: "production" }]) expect(run(approved, env).ok).toBe(true);
  });
  it("counts a changed status template as a change", () => {
    const other = fingerprint(record, { ...STATUS, stepsUnknown: "You can use these steps today." });
    expect(other).not.toBe(fingerprint(record));
    expect(approvalOf({ ...record, approved: { ...approved.approved, fingerprint: other } })).toBe("changed since approval");
  });
  it("covers every status word on the page, the lead-in included", () => {
    expect(fingerprint(record, { ...STATUS, answerLead: "This applies today." })).not.toBe(fingerprint(record));
    expect(fingerprint(record, { ...STATUS, passageUnknown: "In force today." })).not.toBe(fingerprint(record));
    // No page that shows a passage writes its own date words, or borrows them from elsewhere.
    for (const f of ["screens/Question.jsx", "screens/Home.jsx", "law/LawPanel.jsx"]) {
      const code = fs.readFileSync(path.join(root, "src/components", f), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
      // On the front page only the sample is part of the answer.
      const part = f.endsWith("Home.jsx") ? /function Sample\(\)[\s\S]*?\n\}/.exec(code)[0] : code;
      expect(part, f).not.toMatch(/applies|in force|confirmed|start date|commencement/i);
    }
  });
  it("shows no status words on the built pages but the approved ones", () => {
    const days = DAYS;
    const lines = (html, cls) => [...html.matchAll(new RegExp(`<p class="${cls}"[^>]*>([\\s\\S]*?)</p>`, "g"))]
      .map((m) => m[1].replace(/<[^>]+>/g, "").replace(/&#x27;|&#39;/g, "'").replace(/&amp;/g, "&").trim());
    const cites = citesOf(record);
    const metas = new Set(cites.flatMap((c) => days.map((d) => `${getProvision(c.provision).title}. ${wholePassageStatus(getProvision(c.provision), d, c)}`)));
    const page = readPage("/questions/personal-data-breach");
    const passages = lines(page, "passage-meta");
    expect(passages).toHaveLength(new Set(cites.map(passageKey)).size);
    // The panel beside the answer is drawn in the browser, so render it here.
    const panel = cites.flatMap((cite) => days.flatMap((today) => lines(renderToStaticMarkup(
      createElement(MemoryRouter, null, createElement(LawPanel, { cite, today, narrow: false }))), "law-panel-meta")));
    expect(panel).toHaveLength(cites.length * days.length);
    for (const l of [...passages, ...panel]) expect([...metas]).toContain(l);

    const undated = (l) => l.replace(/On \d+ \w+ \d{4} (they|it)/, "On {day} $1");
    const states = new Set(record.sections.flatMap((section) => section.blocks.filter((b) => b.kind === "when").flatMap((b) => days.map((today) =>
      undated(`${b.status === "answer" ? `${STATUS.answerLead} ` : ""}${statusLines({ kind: b.status, record, section, block: b, today, lookup: getProvision, name: displayLabel }).join(" ")}`)))));
    const shown = lines(page, "answer-state");
    expect(shown.length).toBeGreaterThan(0);
    for (const l of shown) expect([...states]).toContain(undated(l));

    const S8 = getProvision("S8");
    const sample = lines(readPage("/"), "home-sample-src");
    expect(sample).toHaveLength(1);
    expect(days.map((d) => `Section 8(6) of the Act. ${passageStatus(S8, d)}`)).toContain(sample[0]);
  });
  it.each(ANSWERS.map((a) => [a.slug, a]))("shows nothing on %s, its panel or the sample that is not approved, law, or a fixed label", (slug, record) => {
    const FIXED = new Set(["Draft wording.", "Not yet approved, and not published.", "All questions", "The law, word for word", "Show or hide the passages",
      "Open", "on the wiki", "Back to the answer", "Every answer shows its source", "of the Act.", "Choose any blue label to see the words of law behind that sentence.",
      "Read all of", "Close", "…", ".", STATUS.answerLead]);
    const days = DAYS;
    const undated = (l) => l.replace(/On \d+ \w+ \d{4} (they|it)/, "On {day} $1");
    const cites = citesOf(record);
    const words = record.sections.flatMap((s) => [s.heading, ...s.blocks.flatMap((b) => [b, ...(b.items || [])]).flatMap((b) => [b.text, b.strong])])
      .concat(record.question, record.law_note, cites.map(passageText)).filter(Boolean);
    const exact = new Set([...FIXED, ...cites.flatMap((c) => {
      const p = getProvision(c.provision);
      return [citeLabel(c), passageLabel(c), displayLabel(p), p.title, ...days.flatMap((d) => [passageStatus(p, d, c), wholePassageStatus(p, d, c)])];
    }), ...record.sections.flatMap((section) => section.blocks.filter((b) => b.kind === "when").flatMap((b) => days.map((today) =>
      undated(statusLines({ kind: b.status, record, section, block: b, today, lookup: getProvision, name: displayLabel }).join(" ")))))]);
    const strays = (html) => html.split(/<[^>]+>/)
      .map((t) => t.replace(/&#x27;|&#39;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, "&").trim())
      .filter((t) => t && !exact.has(undated(t)) && !words.some((w) => w.includes(t)));

    const article = /<article class="question[\s\S]*<\/article>/.exec(readPage(`/questions/${slug}`))[0];
    expect(strays(article)).toEqual([]);
    if (record === ANSWERS[0]) expect(strays(/<div class="home-sample">[\s\S]*?<\/div>/.exec(readPage("/"))[0])).toEqual([]);
    for (const cite of cites) for (const narrow of [true, false]) for (const chosen of [true, false]) for (const today of days) {
      expect(strays(renderToString(createElement(MemoryRouter, null, createElement(LawPanel, { cite, today, narrow, chosen }))))).toEqual([]);
    }
    expect(strays("<p>You can rely on this now.</p>")).toHaveLength(1);
  });
  it("cannot be pointed at another record from the environment", () => {
    const src = fs.readFileSync(path.join(root, "scripts/check-answer-approval.mjs"), "utf8");
    expect([...src.matchAll(/env\.([A-Z_]+)/g)].map((m) => m[1]).filter((v) => !["VERCEL_ENV", "ALLOW_DRAFT_ANSWERS"].includes(v))).toEqual([]);
  });
  it("does not accept an approval with no name or date", () => {
    expect(approvalOf({ ...record, approved: { fingerprint: fingerprint(record) } })).toBe("not approved");
  });
});

describe("ac6: the check is wired in", () => {
  it("runs before the client build, and on its own in the pull request", () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
    expect(pkg.scripts.build).toMatch(/^npm run check:citations && npm run check:approval && /);
    const wf = fs.readFileSync(path.join(root, "../../.github/workflows/release-gate.yml"), "utf8");
    const job = /\n  answers-approved:\n([\s\S]*?)(?=\n  [a-z-]+:\n|$)/.exec(wf)?.[1] || "";
    expect(job).toContain("check-answer-approval.mjs");
    expect(job).not.toContain("ALLOW_DRAFT_ANSWERS");
  });
});
