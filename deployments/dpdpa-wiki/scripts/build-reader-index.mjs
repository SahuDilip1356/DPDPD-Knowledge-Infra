/**
 * The only writer of src/data/law/reader-index.json (spec wiki-v2-question-first, T1).
 *
 * Reads the 511 answers at the repo root (model-drafted, pending legal review) and
 * records, per provision, how many answers cite it, up to five of their questions and
 * the provisions most often cited with it. A question is kept only if it is listed in
 * src/data/law/reviewed-questions.json. Nothing else from the answers reaches the site:
 * their summaries are model-written and stay out (spec: System context).
 *
 *   evals/corpus/answer_kos.jsonl.gz   (repo root, outside the wiki's build root)
 *        │
 *        ▼
 *   src/data/law/reader-index.json
 *
 *   node scripts/build-reader-index.mjs           write the file
 *   node scripts/build-reader-index.mjs --check   fail if the committed file is stale
 *
 * READER_ANSWERS_FILE points it at another answers file (tests).
 */
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const wiki = path.resolve(here, "..");
const repo = path.resolve(wiki, "..", "..");
const answersPath = process.env.READER_ANSWERS_FILE || path.join(repo, "evals", "corpus", "answer_kos.jsonl.gz");
const outPath = process.env.READER_INDEX_OUT || path.join(wiki, "src", "data", "law", "reader-index.json");
const check = process.argv.includes("--check");

const MAX_QUESTIONS = 5;
const MAX_READ_WITH = 3;
const MIN_TOGETHER = 2;

const fail = (msg) => { console.error(`build-reader-index: ${msg}`); process.exit(1); };

export function buildIndex(answers, provisions, reviewed = null) {
  const order = new Map(provisions.map((p, i) => [p.label, i]));
  const byLabel = Object.fromEntries(provisions.map((p) => [p.label, { answers: [], together: new Map() }]));
  const unknown = new Set();
  for (const a of answers) {
    const cited = [...new Set(a?.body?.cited || [])];
    const known = cited.filter((l) => order.has(l));
    for (const l of cited) if (!order.has(l)) unknown.add(l);
    for (const l of known) {
      byLabel[l].answers.push({ title: a.title, n: known.length });
      for (const o of known) if (o !== l) byLabel[l].together.set(o, (byLabel[l].together.get(o) || 0) + 1);
    }
  }
  const out = {};
  for (const p of provisions) {
    const e = byLabel[p.label];
    if (!e.answers.length) continue;
    // Focused answers first (fewest provisions cited), then by title, so the order is fixed.
    const questions = [...e.answers]
      .filter((x) => !reviewed || reviewed.has(x.title))
      .sort((x, y) => x.n - y.n || x.title.localeCompare(y.title))
      .slice(0, MAX_QUESTIONS).map((x) => x.title);
    const read_with = [...e.together.entries()]
      .filter(([, n]) => n >= MIN_TOGETHER)
      .sort((x, y) => y[1] - x[1] || order.get(x[0]) - order.get(y[0]))
      .slice(0, MAX_READ_WITH)
      .map(([provision, count]) => ({ provision, count }));
    out[p.label] = { answer_count: e.answers.length, questions, read_with };
  }
  return { provisions: out, unknown: [...unknown].sort() };
}

function main() {
  if (!fs.existsSync(answersPath)) fail(`missing ${answersPath}`);
  const raw = fs.readFileSync(answersPath);
  const text = answersPath.endsWith(".gz") ? zlib.gunzipSync(raw).toString("utf8") : raw.toString("utf8");
  const answers = text.split("\n").filter(Boolean).map((l, i) => {
    try { return JSON.parse(l); } catch { return fail(`line ${i + 1} is not JSON`); }
  });
  if (!answers.length) fail("no answers");
  const { provisions } = JSON.parse(fs.readFileSync(path.join(wiki, "src", "data", "law", "provisions.json"), "utf8"));
  const reviewedFile = path.join(wiki, "src", "data", "law", "reviewed-questions.json");
  const reviewed = new Set(JSON.parse(fs.readFileSync(reviewedFile, "utf8")).questions || []);
  const { provisions: index, unknown } = buildIndex(answers, provisions, reviewed);
  if (unknown.length) console.warn(`build-reader-index: skipped unknown labels ${unknown.join(", ")}`);
  const doc = {
    version: 1,
    built_from: { answers: answers.length, answers_sha256: crypto.createHash("sha256").update(raw).digest("hex") },
    provisions: index,
  };
  const body = JSON.stringify(doc, null, 1) + "\n";
  if (check) {
    const current = fs.existsSync(outPath) ? fs.readFileSync(outPath, "utf8") : "";
    if (current !== body) fail(`${path.relative(wiki, outPath)} is stale: run node scripts/build-reader-index.mjs`);
    console.log("build-reader-index: up to date");
    return;
  }
  fs.writeFileSync(outPath, body);
  console.log(`build-reader-index: ${Object.keys(index).length} provisions from ${answers.length} answers`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main();
