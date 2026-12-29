/* What a plain answer says about dates (specs/plain-answers, AC7).

   The wording is fixed here and approved with the answer: STATUS is part of
   the answer's fingerprint, so a change to a template needs a new approval.
   Only the dates and provision names are filled in, from the law file.
   Pure: the caller passes the law lookup, so the build checks can load it. */
import { formatDate, indiaDay, isInForce, partStarts, startOf, startsInParts } from "./dates.js";
import { citesOf } from "./answer-passages.js";

export const STATUS = {
  answerLead: "When this applies.",
  rulesAhead: "The two Rules behind this answer, {rules}, apply from {date}. On {day} they are not in force yet.",
  rulesInForce: "The two Rules behind this answer, {rules}, have been in force since {date}.",
  actUnknown: "We have not yet confirmed when the sections of the Act start.",
  oneAhead: "{names} applies from {date}.",
  manyAhead: "{names} apply from {date}.",
  oneInForce: "{names} has applied since {date}.",
  manyInForce: "{names} have applied since {date}.",
  restUnknown: "We have not yet confirmed when the other sections start.",
  stepsUnknown: "We have not yet confirmed whether you can use these steps today.",
  limitAhead: "The ninety-day limit applies from {date}.",
  limitInForce: "The ninety-day limit has applied since {date}.",
  stepsAhead: "You cannot use these steps yet.",
  passageAhead: "Applies from {date}.",
  passageInForce: "In force since {date}.",
  passageUnknown: "Start date still being checked."
};

const fill = (template, values) => template.replace(/\{(\w+)\}/g, (_, k) => {
  if (!values[k]) throw new Error(`status template needs {${k}}`);
  return values[k];
});
const list = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`);
const number = (label) => Number(label.replace(/\D/g, ""));

/**
 * A Schedule to the Rules starts with the Rule that brings it in ("see rule
 * 8(3)"), so the Rule's sentence speaks for it. Naming it apart would need new
 * templates, and so a new approval of every answer.
 */
function withoutSchedules(provisions) {
  const rules = provisions.filter((p) => p.kind === "rule");
  for (const s of provisions.filter((p) => p.kind === "rules-schedule")) {
    const named = (s.title.replace(/\(\d+\)/g, "").match(/\d+/g) || []).map(Number);
    const mine = rules.filter((r) => named.includes(Number(r.number)));
    if (!mine.length || mine.some((r) => r.in_force_from !== s.in_force_from)) {
      throw new Error(`status template: ${s.label} does not start with a cited Rule`);
    }
  }
  return provisions.filter((p) => p.kind !== "rules-schedule");
}

/** The one start date of the part cited. Cite the part where a section starts in several. */
function dateOf(p, cite) {
  if (startsInParts(p, cite)) throw new Error(`status template: ${p.label} starts in parts, so name the part`);
  return startOf(p, cite);
}

/** The provisions a set of citations rests on: each once, in the law's own order, with the start date of the parts cited. */
function provisionsOf(cites, lookup) {
  const found = new Map();
  for (const c of cites) {
    const p = lookup(c.provision);
    const from = dateOf(p, c);
    if (found.has(p.label) && found.get(p.label).in_force_from !== from) {
      throw new Error(`status template: the cited parts of ${p.label} start on different days`);
    }
    found.set(p.label, { ...p, in_force_from: from });
  }
  return withoutSchedules([...found.values()]).sort((a, b) => number(a.label) - number(b.label));
}

/** One sentence per start date: "Section 8 and Section 13 apply from …". */
function byDate(provisions, today, name) {
  const groups = new Map();
  for (const p of provisions) groups.set(p.in_force_from, [...(groups.get(p.in_force_from) || []), p]);
  return [...groups].sort(([a], [b]) => a.localeCompare(b)).map(([iso, ps]) => {
    const key = `${ps.length > 1 ? "many" : "one"}${isInForce(ps[0], today) ? "InForce" : "Ahead"}`;
    return fill(STATUS[key], { names: list(ps.map((p) => name(p))), date: formatDate(iso) });
  });
}

/** The date line beside a passage of law, for the part cited: "Applies from 13 May 2027." */
export function passageStatus(p, today, cite) {
  const from = dateOf(p, cite);
  if (!from) return STATUS.passageUnknown;
  return fill(isInForce({ in_force_from: from }, today) ? STATUS.passageInForce : STATUS.passageAhead, { date: formatDate(from) });
}

/**
 * The same line where the passage is shown whole, not only the clause cited:
 * "Applies from 13 May 2027. Section 27(1)(d) has applied since 13 November 2026."
 */
export function wholePassageStatus(p, today, { unit } = {}) {
  if (!startsInParts(p, { unit })) return passageStatus(p, today, { unit });
  const rest = p.in_force_by_part ? [] : [passageStatus({ in_force_from: p.in_force_from }, today)];
  return [...rest, ...partStarts(p, today, unit)].join(" ");
}

/**
 * The sentences of a "when" block on a given day.
 * kind "answer": when the whole answer applies. kind "steps": whether the
 * steps in `section` can be used; empty once every one of them is in force.
 * kind "own": the sentence written in the answer itself, in `block`, for one
 * whose Rules start on different days. It is approved with the answer's words;
 * its date is the one shared by the sections it names in `on`.
 */
export function statusLines({ kind, record, section, block, today, lookup, name }) {
  if (kind === "own") {
    const [from, ...others] = [...new Set(block.on.map((l) => lookup(l).in_force_from))];
    if (!from || others.length) throw new Error(`status template: ${block.on.join(", ")} do not share one start date`);
    return [fill(isInForce({ in_force_from: from }, today) ? block.inForce : block.ahead, { date: formatDate(from), day: formatDate(indiaDay(today)) })];
  }
  const provisions = provisionsOf(kind === "steps" ? citesOf({ sections: [section] }) : citesOf(record), lookup);
  const rules = provisions.filter((p) => p.kind === "rule");
  const sections = provisions.filter((p) => p.kind !== "rule");
  const dated = sections.filter((p) => p.in_force_from);
  const unknown = dated.length < sections.length;
  if (rules.some((p) => !p.in_force_from)) throw new Error("status template: a Rule has no start date");

  if (kind === "steps") {
    if (unknown) {
      if (rules.length !== 1) throw new Error("status template: the ninety-day limit rests on one Rule");
      const date = formatDate(rules[0].in_force_from);
      return [STATUS.stepsUnknown, fill(isInForce(rules[0], today) ? STATUS.limitInForce : STATUS.limitAhead, { date })];
    }
    const ahead = provisions.filter((p) => !isInForce(p, today));
    return ahead.length ? [STATUS.stepsAhead, ...byDate(ahead, today, name)] : [];
  }

  if (rules.length !== 2 || rules[0].in_force_from !== rules[1].in_force_from) {
    throw new Error("status template: written for two Rules that start on one day");
  }
  const values = { rules: list(rules.map((p) => name(p))), date: formatDate(rules[0].in_force_from), day: formatDate(indiaDay(today)) };
  const act = !dated.length ? [STATUS.actUnknown] : [...byDate(dated, today, name), ...(unknown ? [STATUS.restUnknown] : [])];
  return [fill(isInForce(rules[0], today) ? STATUS.rulesInForce : STATUS.rulesAhead, values), ...act];
}
