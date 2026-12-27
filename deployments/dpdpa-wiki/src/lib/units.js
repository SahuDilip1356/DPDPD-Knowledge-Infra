/* A provision's numbered sub-sections (sub-rules), as the gazette numbers them
   (spec wiki-v2-question-first, AC3, round-2 rework).

   The home page never cuts the law by hand: a situation line names a provision
   and one of its sub-sections, and the page shows that sub-section whole, from
   its "(n)" to the next. A sub-section starts with "(n) " at the start of the
   text or after a sentence end, a colon or a dash; an Illustration or
   Explanation that follows it is left out, unless the caller asks for the
   `whole` of it, as the plain answers do. A mid-sentence "(1)", as in
   "sub-section (1) of section 9", is not a start. */

const squash = (s) => String(s).replace(/\s+/g, " ").trim();
const START = /(?:^|(?<=[.:;—] )|(?<=—))\( ?(\d+)\) /g;
const ASIDE = /(?<=\. )(?:Illustrations?|Explanation)\b/g;

/** [{ id: "6", text: "(6) In the event of …" }] in gazette order. */
export function unitsOf(text, { whole = false } = {}) {
  const t = squash(text);
  const starts = [...t.matchAll(START)].map((m) => ({ at: m.index, id: m[1] }));
  const asides = whole ? [] : [...t.matchAll(ASIDE)].map((m) => m.index);
  return starts.map((s, i) => {
    const next = starts[i + 1]?.at ?? t.length;
    const aside = asides.find((a) => a > s.at && a < next);
    return { id: s.id, text: t.slice(s.at, aside ?? next).trim() };
  });
}

/** The text of sub-section `id` of a provision's text, or null. */
export function unitText(text, id, options) {
  return unitsOf(text, options).find((u) => u.id === String(id))?.text ?? null;
}
