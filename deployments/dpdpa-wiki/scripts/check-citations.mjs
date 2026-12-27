/**
 * Build gate: no note and no lesson may cite a provision it is not allowed to.
 *
 * Runs before the client build. Exits 1 naming every offending page and label.
 *
 *   provision.note     may cite only provision.note_cites ∪ { its own label }
 *   module lesson      may cite only the module's `provisions`
 *   module quiz item   may cite only labels in its `cites`, all within `provisions`
 *   scenarios page     src/content/scenarios.md, held to the module rules
 *   privacy notice     src/data/privacyNotice.js, held to its own `cites`
 *   plain answers      src/data/answers/*.json, each quote matched to the law file
 *
 * Modules are Markdown under src/content/modules/*.md with front-matter; lessons
 * are the `## ` sections of the body. Absent modules are fine (none authored yet).
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { extractCitations, checkCitations, KNOWN_LABELS } from "../src/lib/citations.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const problems = [];

// ── Provision notes ──
const { provisions } = JSON.parse(fs.readFileSync(path.join(root, "src/data/law/provisions.json"), "utf8"));
for (const p of provisions) {
  if (!p.note) continue;
  const { offenders, unknownAllowed } = checkCitations(p.note, [...(p.note_cites || []), p.label]);
  for (const l of offenders) problems.push(`${p.label} note cites ${l}, not in note_cites`);
  for (const l of unknownAllowed) problems.push(`${p.label} note_cites names unknown label ${l}`);
}

// ── Modules ──
const modDir = path.join(root, "src/content/modules");
const files = (fs.existsSync(modDir) ? fs.readdirSync(modDir).filter((f) => /^\d\d-.*\.md$/.test(f)).sort() : [])
  .map((f) => [f, path.join(modDir, f)]);
// The napkin scenarios page uses the module format and the same rules.
// CHECK_SCENARIOS_FILE lets a test point the gate at a planted copy.
const scenariosFile = process.env.CHECK_SCENARIOS_FILE || path.join(root, "src/content/scenarios.md");
if (fs.existsSync(scenariosFile)) files.push(["scenarios.md", scenariosFile]);
for (const [f, file] of files) {
  const src = fs.readFileSync(file, "utf8");
  const fm = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(src);
  if (!fm) { problems.push(`${f}: no front-matter`); continue; }
  const body = src.slice(fm[0].length);
  const provMatch = /^provisions:\s*\[([^\]]*)\]/m.exec(fm[1]);
  const listed = provMatch ? provMatch[1].split(",").map((s) => s.trim().replace(/^["']|["']$/g, "")).filter(Boolean) : [];
  if (!listed.length) {
    // block-style list
    const block = /^provisions:\s*\n((?:\s+-\s+.*\n?)+)/m.exec(fm[1]);
    if (block) listed.push(...block[1].split("\n").map((l) => l.replace(/^\s+-\s+/, "").trim().replace(/^["']|["']$/g, "")).filter(Boolean));
  }
  if (!listed.length) { problems.push(`${f}: front-matter has no provisions list`); continue; }
  for (const l of listed) if (!KNOWN_LABELS.has(l)) problems.push(`${f}: provisions names unknown label ${l}`);

  const sections = body.split(/^(?=##\s)/m);
  for (const sec of sections) {
    const heading = (/^##\s+(.+)$/m.exec(sec)?.[1] || "(intro)").trim();
    for (const l of extractCitations(sec)) {
      if (!listed.includes(l)) problems.push(`${f} › "${heading}" cites ${l}, outside the module's provisions`);
    }
  }
  // quiz items: each "cites:" line inside the front-matter quiz block
  // both "cites: [S4, R7]" and "cites: S4, R7"
  for (const m of fm[1].matchAll(/^\s+cites:\s*\[?([^\]\n]*)\]?\s*$/gm)) {
    for (const l of m[1].split(",").map((s) => s.trim().replace(/^["']|["']$/g, "")).filter(Boolean)) {
      if (!listed.includes(l)) problems.push(`${f} quiz cites ${l}, outside the module's provisions`);
    }
  }
}

// ── Privacy notice ──
// src/data/privacyNotice.js may cite only its own `cites` list.
// CHECK_PRIVACY_FILE lets a test point the gate at a planted copy.
const privacyFile = process.env.CHECK_PRIVACY_FILE || path.join(root, "src/data/privacyNotice.js");
{
  const { PRIVACY, noticeText } = await import(pathToFileURL(privacyFile).href);
  const { offenders, unknownAllowed } = checkCitations(noticeText(PRIVACY), PRIVACY.cites);
  for (const l of offenders) problems.push(`privacy notice cites ${l}, outside its list`);
  for (const l of unknownAllowed) problems.push(`privacy notice cites list names unknown label ${l}`);
}

// ── Situations on the home page (spec wiki-v2-question-first, AC3) ──
// A line names a provision and one of its numbered sub-sections; the page shows
// that sub-section whole from the law file, so there is no quote to cut.
// CHECK_SITUATIONS_FILE lets a test point the gate at a planted copy.
const situationsFile = process.env.CHECK_SITUATIONS_FILE || path.join(root, "src/data/law/situations.json");
let situationCount = 0;
if (fs.existsSync(situationsFile)) {
  const { unitText } = await import(pathToFileURL(path.join(root, "src/lib/units.js")).href);
  const byLabel = new Map(provisions.map((p) => [p.label, p]));
  const { situations = [] } = JSON.parse(fs.readFileSync(situationsFile, "utf8"));
  const ids = new Set();
  for (const s of situations) {
    situationCount++;
    if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(s.id || "")) problems.push(`situation "${s.id}": id is not kebab-case`);
    if (ids.has(s.id)) problems.push(`situation ${s.id}: duplicate id`);
    ids.add(s.id);
    if (!s.label || s.label.length > 40) problems.push(`situation ${s.id}: label missing or over 40 characters`);
    if (!s.question) problems.push(`situation ${s.id}: no question`);
    if (!s.lines?.length) problems.push(`situation ${s.id}: no lines`);
    for (const l of s.lines || []) {
      if ("quote" in l) problems.push(`situation ${s.id}: line carries its own quote; name a sub-section instead`);
      const p = byLabel.get(l.provision);
      if (!p) { problems.push(`situation ${s.id}: line names unknown provision ${l.provision}`); continue; }
      if (!/^(section|rule)$/.test(p.kind)) problems.push(`situation ${s.id}: ${l.provision} is not a section or rule`);
      if (!/^\d+$/.test(String(l.unit ?? "")) || !unitText(p.text, l.unit)) {
        problems.push(`situation ${s.id}: ${l.provision} has no sub-section (${l.unit})`);
      }
    }
  }
  const { situationLines } = await import(pathToFileURL(path.join(root, "scripts/build-situation-lines.mjs")).href);
  const linesFile = process.env.CHECK_SITUATION_LINES_FILE || path.join(root, "src/data/law/situation-lines.json");
  const saved = fs.existsSync(linesFile) ? fs.readFileSync(linesFile, "utf8") : "";
  if (saved !== JSON.stringify(situationLines(situations, byLabel), null, 1) + "\n") {
    problems.push("situation-lines.json is stale or edited by hand: run node scripts/build-situation-lines.mjs");
  }
}

// ── Plain answers (specs/plain-answers, AC5) ──
// Every citation names a real passage and quotes its exact words, and the
// passages saved for the browser match the law file.
// --answer-file and --passages-file let a test point at planted copies. They are
// arguments, not environment variables, so nothing outside the command can
// make a build check a different file.
let answerCount = 0;
{
  const A = await import(pathToFileURL(path.join(root, "scripts/build-answer-passages.mjs")).href);
  const { citeProblems } = await import(pathToFileURL(path.join(root, "src/lib/answer-passages.js")).href);
  const fileArg = (flag) => {
    const at = process.argv.indexOf(flag);
    if (at < 0) return null;
    if (!process.argv[at + 1]) throw new Error(`${flag} needs a file`);
    return process.argv[at + 1];
  };
  const answerFile = fileArg("--answer-file");
  const answers = (answerFile ? [answerFile] : A.answerFiles()).map(A.readAnswer);
  for (const a of answers) {
    answerCount++;
    if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(a.slug || "")) problems.push(`answer "${a.slug}": slug is not kebab-case`);
    for (const p of citeProblems(a, A.readLaw(), A.readGlossary())) problems.push(`answer ${a.slug}: ${p}`);
  }
  const passagesFile = fileArg("--passages-file") || A.PASSAGES_FILE;
  if (!answerFile && (!fs.existsSync(passagesFile) || fs.readFileSync(passagesFile, "utf8") !== A.passagesText(answers))) {
    problems.push("answers: passages out of date: run node scripts/build-answer-passages.mjs");
  }
}

if (problems.length) {
  console.error(`check-citations: ${problems.length} problem(s)`);
  for (const p of problems) console.error(`  ✗ ${p}`);
  process.exit(1);
}
const notes = provisions.filter((p) => p.note).length;
console.log(`check-citations: ok — ${notes} note(s), ${files.length} module(s), ${situationCount} situation(s), ${answerCount} answer(s) checked`);
