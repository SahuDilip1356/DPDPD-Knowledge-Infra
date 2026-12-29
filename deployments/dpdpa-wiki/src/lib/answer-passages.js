/* The words of law behind a plain answer (specs/plain-answers, AC5).

   Pure: no imports from law.js, because the build checks run this in Node,
   where `virtual:law` does not exist. A citation names a provision and, where
   there is one, a numbered sub-section and a lettered clause. The reader is
   always shown the whole sub-section; the clause only narrows where the quoted
   words must be found. Section 2 has no numbered parts, so its definitions
   come from the glossary, which is itself drawn from the law file. */
import { unitText } from "./units.js";

const squash = (s) => String(s).replace(/\s+/g, " ").trim();
/* The gazette text of a chapter's last section runs into the next heading. */
const NEXT_CHAPTER = / CHAPTER [IVXLC]+\b.*$/;

/** "S8(6)", "S2(u)", "S34": the passage a citation opens. */
export function passageKey({ provision, unit, clause }) {
  if (unit) return `${provision}(${unit})`;
  return clause ? `${provision}(${clause})` : provision;
}

/** The citation as written on its label: "S7(1)(b)". */
export function citeKey(c) {
  return c.unit && c.clause ? `${passageKey(c)}(${c.clause})` : passageKey(c);
}

/** Clause `letter` of a passage, whole, with any nested (i), (ii) inside it; or null. */
export function clauseText(text, letter) {
  const starts = [];
  let from = 0;
  for (let code = 97; code <= 122; code++) {
    const marker = `(${String.fromCharCode(code)}) `;
    let at = text.indexOf(marker, from);
    // A clause opens the passage, or follows a dash, a semicolon, or "and"/"or".
    while (at > 0 && !/(?:[;—–:]|\b(?:and|or)) ?$/.test(text.slice(Math.max(0, at - 6), at))) at = text.indexOf(marker, at + 1);
    if (at < 0) break;
    starts.push([String.fromCharCode(code), at]);
    from = at + marker.length;
  }
  const i = starts.findIndex(([l]) => l === letter);
  if (i < 0) return null;
  return text.slice(starts[i][1], starts[i + 1]?.[1] ?? text.length).trim().replace(/;? (?:and|or)$/, ";");
}

/** The clause of an unnumbered provision a phrase sits in: "f" for Section 7(f); or null. */
export function clauseOf(text, words) {
  for (let code = 97; code <= 122; code++) {
    const letter = String.fromCharCode(code);
    const clause = clauseText(text, letter);
    if (clause === null) return null;
    if (clause.includes(words)) return letter;
  }
  return null;
}

/** { text } for the passage a citation opens, or { error }. */
export function passageFor(cite, byLabel, glossary) {
  const p = byLabel.get(cite.provision);
  if (!p) return { error: "unknown provision" };
  if (!cite.unit && cite.clause) {
    const at = squash(p.text);
    const entry = glossary.find((g) => g.provision === cite.provision && g.definition.startsWith(`(${cite.clause}) `));
    const text = entry && squash(entry.definition);
    return text && at.includes(text) ? { text } : { error: "unknown clause" };
  }
  const raw = cite.unit ? unitText(p.text, cite.unit, { whole: true }) : squash(p.text);
  if (!raw) return { error: "unknown unit" };
  return { text: raw.replace(NEXT_CHAPTER, "").trim() };
}

/** Every citation in an answer record, in reading order. */
export function citesOf(record) {
  return record.sections.flatMap((s) => s.blocks).flatMap((b) => [
    ...(b.cites || []),
    ...(b.items || []).flatMap((i) => i.cites || [])
  ]);
}

/** Whether `words` is a run of at least three whole words in `text`; "seventy-two" is one word. */
function hasPhrase(text, words) {
  if (typeof words !== "string" || words.trim() !== words || words.split(" ").length < 3) return false;
  const at = text.indexOf(words);
  if (at < 0) return false;
  const letter = /[\p{L}\p{N}-]/u;
  return !letter.test(text[at - 1] || " ") && !letter.test(text[at + words.length] || " ");
}

/**
 * The text a clause's quote must sit in. A quote of clause (a) may also start
 * at the sub-section's first word, so its "not" is kept, and run into the clause.
 */
function quotable(text, { clause, words }) {
  const own = clauseText(text, clause);
  if (own === null || clause !== "a") return own;
  const start = text.indexOf(own.slice(0, 40));
  const at = text.indexOf(words);
  return at === text.search(/(?<=^\(\d+[A-Z]?\) )\S/) && at < start && at + words.length > start + 4 ? text.slice(0, start) + own : own;
}

/**
 * An outside link shows the reader the website it opens, so the name in the
 * sentence is the address's own host. The page keeps the last word of a cited
 * sentence with its label, unlinked, so the name has to come before it.
 */
function linkHolds({ text, link, cites }) {
  const at = link.text ? text.indexOf(link.text) : -1;
  const end = cites?.length ? text.lastIndexOf(" ") : text.length;
  return at >= 0 && at + link.text.length <= end && link.href.startsWith(`https://${link.text}/`) && /^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(link.text);
}

/** What is wrong with a record's citations: ["S8(6): unknown unit", …]. */
export function citeProblems(record, byLabel, glossary) {
  const out = [];
  for (const c of citesOf(record)) {
    const { text, error } = passageFor(c, byLabel, glossary);
    if (error) { out.push(`${citeKey(c)}: ${error}`); continue; }
    const within = c.unit && c.clause ? quotable(text, c) : text;
    if (within === null) out.push(`${citeKey(c)}: unknown clause`);
    else if (!hasPhrase(within, c.words)) out.push(`${citeKey(c)}: words not in the law: “${c.words}”`);
    // The page marks the first match, so the phrase must be the only one.
    else if (text.indexOf(c.words) !== text.lastIndexOf(c.words)) out.push(`${citeKey(c)}: words appear twice in the passage: “${c.words}”`);
  }
  for (const s of record.sections) for (const b of s.blocks) {
    if (b.kind === "when") continue;
    for (const part of b.kind === "list" ? b.items : [b]) {
      const { link } = part;
      if (link && !linkHolds(part)) out.push(`“${String(part.text).slice(0, 40)}…”: its link must be https and named in the sentence, by the website it opens, before the last word`);
      if (!part.cites?.length && !(typeof part.uncited === "string" && part.uncited.trim())) out.push(`“${String(part.text).slice(0, 40)}…”: no citation`);
    }
  }
  return out;
}

/** { "S8(6)": "(6) In the event of …" } for every passage the records cite. */
export function passagesOf(records, byLabel, glossary) {
  const out = {};
  for (const r of records) for (const c of citesOf(r)) {
    const { text } = passageFor(c, byLabel, glossary);
    if (text) out[passageKey(c)] = text;
  }
  return out;
}
