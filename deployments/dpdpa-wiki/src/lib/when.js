/* Start dates of the Rules, by day (spec wiki-v2-question-first AC11, less its
   count of days: specs/plain-answers AC7). No JSX, so tests can call it with a
   fixed date. */
import { listProvisions, formatDate, isInForce } from "./law.js";

/** [1, 2, 17, 18, 19] → "Rules 1, 2 and 17 to 19". */
function ruleSpans(numbers) {
  const runs = [];
  for (const n of [...numbers].sort((a, b) => a - b)) {
    const run = runs.at(-1);
    if (run && n === run.at(-1) + 1) run.push(n);
    else runs.push([n]);
  }
  const parts = runs.flatMap((r) => (r.length > 2 ? [`${r[0]} to ${r.at(-1)}`] : r.map(String)));
  const said = parts.length > 1 ? `${parts.slice(0, -1).join(", ")} and ${parts.at(-1)}` : parts[0];
  return `${numbers.length > 1 ? "Rules" : "Rule"} ${said}`;
}

/** Each distinct Rule start date, oldest first, with the Rules and Schedules on it. */
export function ruleStartDates(today) {
  const groups = new Map();
  for (const p of listProvisions()) {
    if (!(p.kind === "rule" || p.kind === "rules-schedule") || !p.in_force_from) continue;
    if (!groups.has(p.in_force_from)) groups.set(p.in_force_from, []);
    groups.get(p.in_force_from).push(p);
  }
  return [...groups.entries()].sort(([x], [y]) => x.localeCompare(y)).map(([iso, items]) => ({
    iso,
    date: formatDate(iso),
    inForce: isInForce({ in_force_from: iso }, today),
    rules: ruleSpans(items.filter((p) => p.kind === "rule").map((p) => Number(p.number))),
    items
  }));
}
