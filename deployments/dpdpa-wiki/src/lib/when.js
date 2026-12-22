/* Start dates of the Rules, by day (spec wiki-v2-question-first, AC11). No JSX,
   so tests can call it with a fixed date. */
import { listProvisions, formatDate, isInForce } from "./law.js";

const DAY = 86400000;

/** Whole days from `today` to an ISO date, counted on the calendar in India. */
export function daysUntil(iso, today) {
  const ist = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(today);
  return Math.round((Date.parse(`${iso}T00:00:00Z`) - Date.parse(`${ist}T00:00:00Z`)) / DAY);
}

/** Each distinct Rule start date, oldest first, with the Rules and Schedules on it. */
export function ruleStartDates(today) {
  const groups = new Map();
  for (const p of listProvisions()) {
    if (!(p.kind === "rule" || p.kind === "rules-schedule") || !p.in_force_from) continue;
    if (!groups.has(p.in_force_from)) groups.set(p.in_force_from, []);
    groups.get(p.in_force_from).push(p);
  }
  return [...groups.entries()].sort(([x], [y]) => x.localeCompare(y)).map(([iso, items]) => {
    // "In force" follows the provision pages' badges exactly; the count never reads 0 days.
    const inForce = isInForce({ in_force_from: iso }, today);
    const days = Math.max(1, daysUntil(iso, today));
    return { iso, date: formatDate(iso), inForce, days, items };
  });
}
