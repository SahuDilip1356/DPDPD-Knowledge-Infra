/**
 * Release gate: no page shows a start date for the law that nobody confirmed
 * (specs/plain-answers/evals-consent.md, E4).
 *
 * The dates below are written out by hand from Rule 1 of the DPDP Rules, 2025,
 * apart from the law file, so an error in that file cannot agree with itself.
 * The Act's own start dates are not confirmed yet, so every section must carry
 * none. When a notification is confirmed, change this list and the law file in
 * one reviewed commit.
 *
 *   node scripts/check-law-dates.mjs
 */
import fs from "node:fs";
import { fileURLToPath } from "node:url";

const rules = (...n) => n.map((x) => `R${x}`);
const CONFIRMED = {
  "2025-11-13": [...rules(1, 2, 17, 18, 19, 20, 21), "SCH-FIFTH", "SCH-SIXTH"],
  "2026-11-13": [...rules(4), "SCH-FIRST"],
  "2027-05-13": [...rules(3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 22, 23), "SCH-SECOND", "SCH-THIRD", "SCH-FOURTH", "SCH-SEVENTH"]
};
const UNCONFIRMED = [...Array.from({ length: 44 }, (_, i) => `S${i + 1}`), "ACT-SCHEDULE"];

const expected = new Map(UNCONFIRMED.map((l) => [l, null]));
for (const [date, labels] of Object.entries(CONFIRMED)) for (const l of labels) expected.set(l, date);

// --file is for the tests: an argument, so nothing in a build's environment can set it.
const at = process.argv.indexOf("--file");
const file = at > 0 ? process.argv[at + 1] : fileURLToPath(new URL("../src/data/law/provisions.json", import.meta.url));
const found = new Map(JSON.parse(fs.readFileSync(file, "utf8")).provisions.map((p) => [p.label, p.in_force_from]));

const say = (d) => (d === null ? "no date" : d === undefined ? "nothing" : d);
const wrong = [...new Set([...expected.keys(), ...found.keys()])].filter((l) => expected.get(l) !== found.get(l));
if (wrong.length) {
  for (const l of wrong) console.error(`check-law-dates: ${l} has ${say(found.get(l))}, expected ${say(expected.get(l))}`);
  process.exit(1);
}
console.log(`check-law-dates: ok — ${found.size} provisions, ${UNCONFIRMED.length} with no confirmed start date`);
