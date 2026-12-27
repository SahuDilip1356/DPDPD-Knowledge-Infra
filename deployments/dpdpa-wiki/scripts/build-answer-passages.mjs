/**
 * The only writer of src/data/answers/passages.json (specs/plain-answers, AC5).
 *
 * The browser does not carry the gazette text of every provision, so the
 * passages the plain answers cite are read from the law file here and saved
 * beside the answers. Nothing in the file is typed by hand.
 *
 *   node scripts/build-answer-passages.mjs           write it
 *   node scripts/build-answer-passages.mjs --check   fail if it is out of date
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { passagesOf } from "../src/lib/answer-passages.js";

const wiki = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
export const ANSWERS_DIR = path.join(wiki, "src/data/answers");
export const PASSAGES_FILE = path.join(ANSWERS_DIR, "passages.json");
const json = (p) => JSON.parse(fs.readFileSync(p, "utf8"));

export const readLaw = () => new Map(json(path.join(wiki, "src/data/law/provisions.json")).provisions.map((p) => [p.label, p]));
export const readGlossary = () => json(path.join(wiki, "src/data/law/glossary.json"));
export const answerFiles = () => fs.readdirSync(ANSWERS_DIR).filter((f) => f.endsWith(".json") && f !== "passages.json").sort().map((f) => path.join(ANSWERS_DIR, f));
export const readAnswer = (file) => json(file);
export const passagesText = (records) => JSON.stringify(passagesOf(records, readLaw(), readGlossary()), null, 1) + "\n";

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const text = passagesText(answerFiles().map(readAnswer));
  if (process.argv.includes("--check")) {
    if (!fs.existsSync(PASSAGES_FILE) || fs.readFileSync(PASSAGES_FILE, "utf8") !== text) {
      console.error("build-answer-passages: passages out of date: run node scripts/build-answer-passages.mjs");
      process.exit(1);
    }
  } else fs.writeFileSync(PASSAGES_FILE, text);
  console.log(`build-answer-passages: ok — ${Object.keys(JSON.parse(text)).length} passages`);
}
