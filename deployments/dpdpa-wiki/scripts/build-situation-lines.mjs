/**
 * The only writer of src/data/law/situation-lines.json (spec wiki-v2-question-first, AC3).
 *
 * The browser does not carry the gazette text of every provision, so the
 * sub-sections the home page shows are read from the law file here and saved
 * beside situations.json, keyed "S8(6)". Nothing in it is typed by hand;
 * scripts/check-citations.mjs fails the build if it drifts from the law file.
 *
 *   node scripts/build-situation-lines.mjs
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { unitText } from "../src/lib/units.js";

const wiki = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const law = path.join(wiki, "src", "data", "law");
const { provisions } = JSON.parse(fs.readFileSync(path.join(law, "provisions.json"), "utf8"));
const { situations } = JSON.parse(fs.readFileSync(path.join(law, "situations.json"), "utf8"));
const byLabel = new Map(provisions.map((p) => [p.label, p]));

export function situationLines(situations, byLabel) {
  const out = {};
  for (const s of situations) for (const l of s.lines) {
    const text = unitText(byLabel.get(l.provision)?.text || "", l.unit);
    if (text) out[`${l.provision}(${l.unit})`] = text;
  }
  return out;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const lines = situationLines(situations, byLabel);
  fs.writeFileSync(path.join(law, "situation-lines.json"), JSON.stringify(lines, null, 1) + "\n");
  console.log(`build-situation-lines: ${Object.keys(lines).length} sub-sections`);
}
