/* The front page's search (specs/plain-answers, AC8, AC9).

   A fixed list, matched on the reader's own device: the questions, every
   provision and every defined term, with the everyday words people use for
   them (src/data/search-words.json). Nothing typed leaves the page. This file
   is a chunk of its own, loaded when the search box is first used.

   Typed text is only ever split into plain words and compared; no pattern is
   built from it. */
import words from "../data/search-words.json";
import topics from "../data/search-topics.json";
import { cards } from "virtual:answers";
import { answerRoute } from "../data/answers/links";
import { listProvisions, listGlossary, getProvision, displayLabel, routeFor, documentOf, formatDate, isInForce } from "./law";

const STOP = new Set("my am must a an the is was were i to of do does can what how if in on for about it me and or has have been by with when who where are that this from will be take".split(" "));
const COMMON = new Set("data personal section rule act law sec s".split(" "));
// Said in every kind of question: they decide only when no other word finds anything.
const WEAK = new Set("account phone number company ask".split(" "));
const MOST_WORDS = 24;

const split = (s) => s.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
const startLine = (p, today) => {
  const on = isInForce(p, today);
  return on === null ? "Start date still being checked" : `${on ? "In force since" : "Applies from"} ${formatDate(p.in_force_from)}`;
};

/* Most people who type "shop" or "business" have a complaint about one, so the
   organisations page shows only when every word typed is a business word, whole:
   "small shop", not "shop took my photo". `alongside` words ("app", "company")
   are allowed but do not count on their own. A word in another script counts as
   a word that is not on the list, and so does "who": it asks about someone else.
   One-letter pieces ("i'm", "shop's", "2 shops") are skipped. */
const onlyOwnWords = (e, alongside) => ({
  ...e,
  fits: (typed) => {
    if (/[^\P{L}a-z]/iu.test(typed)) return false;
    const said = split(typed).filter((w) => w.length > 1 && (w === "who" || !STOP.has(w)));
    return said.every((w) => e.inWords.includes(w) || alongside.includes(w)) && said.some((w) => e.inWords.includes(w));
  }
});

let list = null;
function entries() {
  if (list) return list;
  const entry = (e, extra = "") => ({ ...e, inTitle: split(e.title), inWords: split(extra) });
  list = [
    ...cards.map((a) => {
      const rule = getProvision(a.rule);
      const card = entry({
        title: a.question, kind: "Plain answer", to: answerRoute(a.slug),
        note: (today) => `${displayLabel(rule)} ${isInForce(rule, today) ? "in force since" : "applies from"} ${formatDate(rule.in_force_from)}`
      }, words[a.slug]);
      // An answer with a "-with" list comes after every other subject: "see" and "copy" are said about all of them.
      const alongside = words[`${a.slug}-with`];
      return alongside ? onlyOwnWords(card, split(alongside)) : card;
    }),
    entry({ title: "What applies when", kind: "Start dates of the Rules", to: "/#when", note: () => "On this page" }, words.when),
    onlyOwnWords(entry({ title: "For organisations", kind: "Page", to: "/for-organisations", note: () => "Situations, the course and common questions" }, words.organisations), split(words["organisations-with"])),
    ...listProvisions().map((p) => entry({
      title: /schedule/i.test(p.title) ? p.title : `${displayLabel(p)}: ${p.title}`,
      kind: documentOf(p).short, to: routeFor(p), note: (today) => startLine(p, today), label: p.label, official: split(p.title).join(" ")
    }, words[p.label])),
    ...listGlossary().map((g) => entry({ title: g.term, kind: "Definition", to: `/glossary/${g.slug}`, note: () => g.clause }))
  ];
  return list;
}

/**
 * The page of the first subject typed, asked in the order of search-topics.json:
 * a breach, a complaint, deleting, consent, then the words that go with any of
 * them, such as "stop". A fixed order, because adding up points let one word tip
 * a search about something else. `with` means one of those words is needed too.
 */
function subject(keys) {
  const typed = (list) => list.split(" ").some((w) => keys.includes(w));
  return topics.find((t) => typed(t.any) && (!t.with || typed(t.with)))?.to;
}

/** "section 6", "sec. 33", "rule 7" → the provision named, or null. */
function named(typed) {
  const m = /\b(section|sec|s|rule|r)\b\.?\s*(\d{1,2})\b/i.exec(typed);
  return m ? `${/^r/i.test(m[1]) ? "R" : "S"}${Number(m[2])}` : null;
}

const hit = (list, k) => list.some((w) => w === k || (k.length > 3 && w.startsWith(k)));

/** Up to six results, best first: [{ title, kind, note, to }]. */
export function find(typed, today = new Date()) {
  const text = String(typed).slice(0, 5000);
  const said = [...new Set(split(text))].filter((w) => !STOP.has(w));
  const telling = said.filter((w) => !COMMON.has(w));
  const words = telling.length ? telling : said;
  const intent = rank(text, words.filter((w) => !WEAK.has(w)), today);
  return intent.length ? intent : rank(text, words, today);
}

/** The entries that hold any of the words, best first. */
function rank(text, words, today) {
  const keys = words.slice(0, MOST_WORDS);
  if (!keys.length) return [];
  const label = named(text.slice(0, 200));
  const first = subject(keys);
  const whole = keys.join(" ");
  const asTyped = split(text).join(" ");
  return entries()
    .map((e, i) => {
      if (e.fits && !e.fits(text)) return { e, score: 0, i };
      // A plain answer needs one of its own words: its title also holds words such as "ask" and "company".
      if (i < cards.length && !keys.some((k) => hit(e.inWords, k))) return { e, score: 0, i };
      let score = 0;
      // An answer's own word counts in full, in its title or not.
      for (const k of keys) score += i < cards.length && hit(e.inWords, k) ? 4 : hit(e.inTitle, k) ? 3 : hit(e.inWords, k) ? 4 : 0;
      if (score && i < cards.length) score += 1; // a plain answer comes first on a tie
      if (e.to === first) score += 100;
      if (label && e.label === label) score += 200;
      const name = e.inTitle.join(" ");
      if (keys.length > 1 && (name === whole || name === asTyped || e.official === asTyped)) score += 300; // the term, title or question itself
      return { e, score, i };
    })
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score || a.i - b.i)
    .slice(0, 6)
    .map(({ e }) => ({ title: e.title, kind: e.kind, note: e.note(today), to: e.to }));
}

/** What the reader typed, short enough to say back. */
export function clip(typed) {
  const s = String(typed).replace(/\s+/g, " ").trim();
  return s.length > 80 ? `${s.slice(0, 80)}…` : s;
}
