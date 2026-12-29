/**
 * Date helpers for commencement. No imports, so the browser bundle, the
 * prerender and the Vite plugin that builds the course records share them.
 */

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

/** "2027-05-13" → "13 May 2027". Done by hand so the output does not depend on the build machine's locale. */
export function formatDate(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
  if (!m) return "";
  return `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${Number(m[1])}`;
}

const INDIA_AHEAD = 5.5 * 60 * 60 * 1000; // UTC+5:30, all year

/**
 * The calendar day in India at a moment: "2027-05-13". Worked out by hand,
 * because browsers have disagreed on how a locale writes its dates.
 */
export function indiaDay(onDate = new Date()) {
  return new Date(onDate.getTime() + INDIA_AHEAD).toISOString().slice(0, 10);
}

/**
 * True/false when the record carries a commencement date; null when the date is
 * not known. A provision starts at midnight in India, not midnight UTC.
 */
export function isInForce(p, onDate = new Date()) {
  if (!p.in_force_from) return null;
  return p.in_force_from <= indiaDay(onDate);
}

/* Four sections of the Act do not start on one day. Their record lists the
   parts with a date of their own in `in_force_parts`; the rest of the section
   starts on `in_force_from`. `in_force_by_part` marks a section (1 and 44)
   whose parts are all listed, so no date is given for it as a whole. */

/** The start date of the part a citation names: { unit: "27(1)" is "1", clause: "d" }. */
export function startOf(p, { unit, clause } = {}) {
  const part = unit && p.in_force_parts?.find((x) => x.units.includes(String(unit)) || x.units.includes(`${unit}(${clause})`));
  if (part) return part.from;
  // Every dated part of this section is listed, so a part that is not has no date: Section 1(1).
  return unit && p.in_force_by_part ? null : p.in_force_from;
}

/** Whether what is cited holds a part with its own date, so no one date fits: Section 6, Section 27(1), all of Section 44. */
export function startsInParts(p, { unit, clause } = {}) {
  return (p.in_force_parts || []).some((x) => !unit || (!clause && x.units.some((u) => u.startsWith(`${unit}(`))));
}

/** "Section 6(9) applies from 13 November 2026." for each part with its own date; with a unit, only the parts inside it. */
export function partStarts(p, onDate = new Date(), unit) {
  return (p.in_force_parts || []).filter((x) => !unit || x.units.some((u) => u.startsWith(`${unit}(`))).map((x) => {
    const many = x.units.length > 1;
    const verb = isInForce({ in_force_from: x.from }, onDate) ? (many ? "have applied since" : "has applied since") : (many ? "apply from" : "applies from");
    return `${x.name} ${verb} ${formatDate(x.from)}.`;
  });
}
