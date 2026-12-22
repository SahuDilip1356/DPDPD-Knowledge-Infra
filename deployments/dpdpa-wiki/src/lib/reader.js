/* What the checked answers say about a provision (spec wiki-v2-question-first,
   AC7, AC8). Built by scripts/build-reader-index.mjs; titles and counts only. */
import index from "../data/law/reader-index.json";

/** { answer_count, questions, read_with } for a provision label, or null. */
export function readerFor(label) {
  return index.provisions[label] || null;
}
