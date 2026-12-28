import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { readPage, builtRoutes, DIST, ROOT } from "./helpers/dist.js";
import { ANSWERS } from "../src/data/answers/index.js";
import passages from "../src/data/answers/passages.json";
import { passageKey } from "../src/lib/answer-passages.js";

// Spec, non-functional: no page loads more than 200 KB gzipped of JS for first render.
const BUDGET = 200 * 1000;

const gz = new Map();
const gzipSize = (file) => {
  if (!gz.has(file)) gz.set(file, zlib.gzipSync(fs.readFileSync(path.join(DIST, file)), { level: 9 }).length);
  return gz.get(file);
};

/** Static imports of a built chunk ("./x.js" → "assets/x.js"); dynamic import() is not followed. */
function staticImports(file) {
  const code = fs.readFileSync(path.join(DIST, file), "utf8");
  const out = [];
  for (const m of code.matchAll(/\bfrom\s*["'](\.\/[^"']+\.js)["']|\bimport\s*["'](\.\/[^"']+\.js)["']/g)) {
    out.push(path.posix.join(path.posix.dirname(file), m[1] || m[2]));
  }
  return out;
}

/** Every JS file a document loads before its first render: its entry and preloads, with their static imports. */
function pageScripts(html) {
  const roots = [
    ...[...html.matchAll(/<script type="module"[^>]*src="\/([^"]+)"/g)].map((m) => m[1]),
    ...[...html.matchAll(/<link rel="modulepreload"[^>]*href="\/([^"]+)"/g)].map((m) => m[1])
  ];
  const seen = new Set();
  const walk = (f) => {
    if (seen.has(f)) return;
    seen.add(f);
    staticImports(f).forEach(walk);
  };
  roots.forEach(walk);
  return seen;
}

const kb = (n) => `${(n / 1000).toFixed(1)} KB`;
const total = (files) => [...files].reduce((n, f) => n + gzipSize(f), 0);

describe("JS budget (spec: ≤ 200 KB gzipped per page)", () => {
  const routes = builtRoutes().filter((r) => !r.startsWith("/workspace"));

  it("has pages to measure", () => {
    expect(routes.length).toBeGreaterThan(100);
  });

  it("keeps every public page, and 404.html, within budget", () => {
    const pages = [...routes.map((r) => [r, readPage(r)]), ["404.html", fs.readFileSync(path.join(DIST, "404.html"), "utf8")]];
    const over = [];
    for (const [route, html] of pages) {
      const size = total(pageScripts(html));
      if (size > BUDGET) over.push(`${route}: ${kb(size)}`);
    }
    expect(over, "pages over budget").toEqual([]);
  });

  it("preloads each page's own screen, and its provision or module when it has one", () => {
    const expectations = [
      ["/", /\/Home-/],
      ["/act/section-6", /\/Provision-/],
      ["/act/section-6", /\/S6-/],
      ["/rules/schedule-first", /\/SCH-FIRST-/],
      ["/learn/core-rules", /\/Module-/],
      ["/learn/core-rules", /\/core-rules-/],
      ["/learn/core-rules/quiz", /\/Quiz-/],
      ["/glossary", /\/Glossary-/]
    ];
    for (const [route, chunk] of expectations) {
      const preloads = [...readPage(route).matchAll(/<link rel="modulepreload"[^>]*href="([^"]+)"/g)].map((m) => m[1]);
      expect(preloads.some((f) => chunk.test(f)), `${route} preloads ${chunk}`).toBe(true);
    }
  });

  it("stays within budget whichever screen and data chunk a page combines", () => {
    // Independent of the route table: the entry, plus the heaviest screen,
    // plus the heaviest provision or module chunk, still fits.
    const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, "dist-ssr", "client-manifest.json"), "utf8"));
    const closure = (key, into = new Set()) => {
      const e = manifest[key];
      if (!into.has(e.file)) {
        into.add(e.file);
        (e.imports || []).forEach((k) => closure(k, into));
      }
      return into;
    };
    const entry = closure("index.html");
    const extra = (key) => total([...closure(key)].filter((f) => !entry.has(f)));
    const keys = Object.keys(manifest);
    const heaviest = (keysOf) => Math.max(0, ...keysOf.map(extra));
    const worst =
      total(entry) +
      heaviest(keys.filter((k) => k.startsWith("src/components/screens/"))) +
      heaviest(keys.filter((k) => k.startsWith("virtual:")));
    expect(worst, `worst case ${kb(worst)}`).toBeLessThanOrEqual(BUDGET);
  });

  it("ships no Markdown parser and no gazette text in the entry", () => {
    const entry = [...pageScripts(readPage("/"))].map((f) => fs.readFileSync(path.join(DIST, f), "utf8")).join("\n");
    expect(entry).not.toContain("marked(): input parameter");
    // The home page's ten situation sub-sections are the one exception (wiki v2,
    // AC3); any other gazette text stays out of the entry.
    expect(entry).not.toContain("Every request for consent under the provisions of this Act");
    expect(entry).not.toContain("Illustration. X, an individual, downloads");
  });

  it("loads no answer's text on the front page beyond the sample it shows", () => {
    // evals-consent.md, E8: the page lists every answer by its title only.
    const entry = [...pageScripts(readPage("/"))].map((f) => fs.readFileSync(path.join(DIST, f), "utf8")).join("\n");
    // The longest run without a quote mark, which a bundler may escape.
    const piece = (t) => t.split(/["'`\\]/).sort((a, b) => b.length - a.length)[0].slice(0, 90);
    // Search loads its own files on first use; they may name an answer, never quote it.
    const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, "dist-ssr", "client-manifest.json"), "utf8"));
    const files = (key, into = new Set()) => {
      if (!into.has(key)) { into.add(key); (manifest[key].imports || []).forEach((k) => files(k, into)); }
      return into;
    };
    const later = [...files("src/lib/search.js")].map((k) => fs.readFileSync(path.join(DIST, manifest[k].file), "utf8")).join("\n");
    for (const a of ANSWERS) for (const t of a.sections.flatMap((s) => s.blocks).map((b) => b.text).filter(Boolean).slice(a === ANSWERS[0] ? 1 : 0)) {
      expect(later.includes(piece(t)), `search: ${t}`).toBe(false);
    }
    for (const a of ANSWERS) {
      expect(entry, a.slug).toContain(a.question);
      const texts = a.sections.flatMap((s) => s.blocks).flatMap((b) => [b, ...(b.items || [])]).map((b) => b.text).filter(Boolean);
      for (const t of texts.slice(a === ANSWERS[0] ? 1 : 0)) expect(entry.includes(piece(t)), `${a.slug}: ${t}`).toBe(false);
    }
    const sample = passageKey(ANSWERS[0].sections[0].blocks[0].cites[0]);
    // The Section 2 definitions are the glossary's, which every page's law list already carries.
    for (const [key, words] of Object.entries(passages).filter(([k]) => !k.startsWith("S2("))) expect(entry.includes(piece(words)), key).toBe(key === sample);
  });

  it("keeps the situation sub-sections small", () => {
    expect(fs.statSync(path.resolve(DIST, "../src/data/law/situation-lines.json")).size).toBeLessThan(8 * 1024);
  });
});
