/**
 * Release gate: no page shows a start date for the law that nobody confirmed
 * (specs/plain-answers/evals-consent.md, E4).
 *
 * The dates below are written out by hand, apart from the law file, so an error
 * in that file cannot agree with itself: the Rules from Rule 1 of the DPDP
 * Rules, 2025, the Act from G.S.R. 843(E) of 13 November 2025. When a new
 * notification is confirmed, change this list and the law file in one reviewed
 * commit.
 *
 *   node scripts/check-law-dates.mjs
 */
import fs from "node:fs";
import { fileURLToPath } from "node:url";

const rules = (...n) => n.map((x) => `R${x}`);
const act = (...n) => n.map((x) => `S${x}`);
const upTo = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
const CONFIRMED = {
  "2025-11-13": [...act(1, 2, ...upTo(18, 26), 35, ...upTo(38, 44)), ...rules(1, 2, 17, 18, 19, 20, 21), "SCH-FIFTH", "SCH-SIXTH"],
  "2026-11-13": [...rules(4), "SCH-FIRST"],
  "2027-05-13": [...act(...upTo(3, 17), ...upTo(27, 34), 36, 37), "ACT-SCHEDULE", ...rules(3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 22, 23), "SCH-SECOND", "SCH-THIRD", "SCH-FOURTH", "SCH-SEVENTH"]
};
/** Parts of a section with a date of their own. */
const PARTS = {
  S1: "2 2025-11-13",
  S6: "9 2026-11-13",
  S27: "1(d) 2026-11-13",
  S44: "1,3 2025-11-13; 2 2027-05-13"
};
/** Sections with no date as a whole, because every part has its own. */
const BY_PART = ["S1", "S44"];

const expected = new Map();
for (const [date, labels] of Object.entries(CONFIRMED)) for (const l of labels) expected.set(l, date);

// --file is for the tests: an argument, so nothing in a build's environment can set it.
const at = process.argv.indexOf("--file");
const file = at > 0 ? process.argv[at + 1] : fileURLToPath(new URL("../src/data/law/provisions.json", import.meta.url));
const found = new Map(JSON.parse(fs.readFileSync(file, "utf8")).provisions.map((p) => [p.label, p]));

const say = (d) => (d === null ? "no date" : d === undefined ? "nothing" : d);
const wrong = [...new Set([...expected.keys(), ...found.keys()])].filter((l) => expected.get(l) !== found.get(l)?.in_force_from);
for (const l of wrong) console.error(`check-law-dates: ${l} has ${say(found.get(l)?.in_force_from)}, expected ${say(expected.get(l))}`);

const partsOf = (p) => (p.in_force_parts || []).map((x) => `${x.units.join(",")} ${x.from}`).join("; ");
const badParts = [...found.values()].filter((p) => partsOf(p) !== (PARTS[p.label] || "") || !!p.in_force_by_part !== BY_PART.includes(p.label));
for (const p of badParts) console.error(`check-law-dates: the parts of ${p.label} have "${partsOf(p)}", expected "${PARTS[p.label] || ""}"`);

if (wrong.length || badParts.length) process.exit(1);
console.log(`check-law-dates: ok — ${found.size} provisions, every start date confirmed`);
