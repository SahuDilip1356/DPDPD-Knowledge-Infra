/**
 * The privacy notice: the short notice at the checklist form and /privacy.
 * Evals: specs/wiki-privacy-notice/evals.md, E1 to E6.
 */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { readPage, builtRoutes, bodyText, title, meta, canonical, DIST, ROOT } from "./helpers/dist.js";
import { PRIVACY, NOTICE_VERSION, PRIVACY_PATH, DPO_EMAIL, noticeText } from "../src/data/privacyNotice.js";
import { subscriberRecord } from "../src/lib/subscribe.js";

const home = readPage("/for-organisations");
const page = readPage(PRIVACY_PATH);
const built = builtRoutes().length > 0;

describe("E1: the notice sits at the checklist form", () => {
  it.runIf(built)("the capture section carries the notice and links to /privacy", () => {
    const section = /<section class="capture"[\s\S]*?<\/section>/.exec(home)?.[0];
    expect(section, "capture section").toBeTruthy();
    const text = bodyText(`<body>${section}</body>`);
    expect(text).toContain(PRIVACY.formNotice.lead);
    expect(section).toContain(`href="${PRIVACY_PATH}"`);
    expect(section).toContain(`href="mailto:${DPO_EMAIL}"`);
    // the old promise is gone
    expect(text).not.toContain("and nothing else unless you ask");
  });
});

describe("E2: /privacy is a real public page", () => {
  it.runIf(built)("prerenders with its own title, description, canonical and one H1", () => {
    expect(page, "dist/privacy/index.html").toBeTruthy();
    expect(title(page)).toBe(PRIVACY.title);
    expect(meta(page, "description")).toBeTruthy();
    expect(canonical(page)).toBe(`https://dpdpa.wiki${PRIVACY_PATH}`);
    expect(page.match(/<h1[\s>]/g)).toHaveLength(1);
  });

  it.runIf(built)("is in the sitemap", () => {
    const sitemap = fs.readFileSync(path.join(DIST, "sitemap.xml"), "utf8");
    expect(sitemap).toContain(`<loc>https://dpdpa.wiki${PRIVACY_PATH}</loc>`);
  });

  it.runIf(built)("its title and description are not shared with any other page", () => {
    const own = [title(page), meta(page, "description")];
    for (const route of builtRoutes()) {
      if (route === PRIVACY_PATH || route.startsWith("/workspace")) continue;
      const html = readPage(route);
      expect(title(html), route).not.toBe(own[0]);
      expect(meta(html, "description"), route).not.toBe(own[1]);
    }
  });

  it.runIf(built)("every public page's footer links to it", () => {
    for (const route of builtRoutes()) {
      if (route.startsWith("/workspace")) continue;
      const footer = /<footer class="pub-footer"[\s\S]*?<\/footer>/.exec(readPage(route))?.[0] || "";
      expect(footer, route).toContain(`href="${PRIVACY_PATH}"`);
    }
  });
});

describe("E3: the notice names what the law asks it to", () => {
  const required = [
    "Saral Privacy", "Data Fiduciary", DPO_EMAIL, "Dilip Sahu",
    "email address", "page you signed up on", "time", "version of this notice",
    "send you the checklist", "Supabase", "Mumbai", "Vercel", "Google Fonts",
    "12 months", "withdraw your consent", "Section 6(4)", "Section 11", "Section 12",
    "Section 13", "Section 14", "Data Protection Board of India", NOTICE_VERSION.replace("wiki-privacy-", "Version ")
  ];
  it("the notice text holds every required item", () => {
    const text = noticeText();
    for (const s of required) expect(text, s).toContain(s);
  });
  it.runIf(built)("and so does the built page", () => {
    const text = bodyText(page);
    for (const s of required) expect(text, s).toContain(s);
  });
});

describe("E4: a sign-up records the notice version and nothing more", () => {
  it("builds exactly the expected record", () => {
    const rec = subscriberRecord({ email: "  a@b.in ", intent: "checklist", sourcePath: "/", score: null });
    expect(rec).toEqual({
      email: "a@b.in",
      intent: "checklist",
      source_path: "/",
      assessment_score: null,
      metadata: { notice_version: NOTICE_VERSION }
    });
  });
  it("the form inserts that record and no other", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/components/home/SubscribeForm.jsx"), "utf8");
    const inserts = [...src.matchAll(/\.insert\(([^)]*\))?\)/g)].map((m) => m[0]);
    expect(inserts).toEqual([".insert(subscriberRecord({ email: value, intent, sourcePath: window.location.pathname, score }))"]);
  });
});

describe("E5: the citation gate covers the notice", () => {
  const run = (file) => {
    try {
      execFileSync("node", ["scripts/check-citations.mjs"], { cwd: ROOT, env: { ...process.env, CHECK_PRIVACY_FILE: file }, stdio: "pipe" });
      return "";
    } catch (err) {
      return String(err.stdout) + String(err.stderr);
    }
  };
  it("passes on the real notice", () => {
    expect(run(path.join(ROOT, "src/data/privacyNotice.js"))).toBe("");
  });
  it("fails a planted citation outside the notice's list", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/data/privacyNotice.js"), "utf8");
    // The notice module has no imports, so a copy anywhere loads the same way.
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "privacy-"));
    try {
      const planted = path.join(dir, "privacyNotice.js");
      fs.writeFileSync(planted, src.replace("raise a grievance (Section 13)", "raise a grievance (Section 13 and Section 44)"));
      expect(run(planted)).toMatch(/privacy notice cites S44, outside its list/);
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });
});

describe("E6: no commencement date is claimed", () => {
  const re = /in force (from|since|on)|applies from|comes? into force|commenc/i;
  it("in the notice text", () => {
    expect(noticeText()).not.toMatch(re);
  });
  it.runIf(built)("on the built page", () => {
    expect(bodyText(page)).not.toMatch(re);
  });
});
