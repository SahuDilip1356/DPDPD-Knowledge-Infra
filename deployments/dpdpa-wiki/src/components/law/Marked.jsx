import React from "react";
import { getProvision, displayLabel } from "../../lib/law";
import { clauseOf } from "../../lib/answer-passages";

export const unitPart = (c) => (c.unit ? `(${c.unit})` : "");
export const clausePart = (c) => (c.clause ? `(${c.clause})` : "");

/** "Section 8(6)", "Rule 7(1)(b)"; "Section 7(f)" where the words sit in a clause of a provision with no sub-sections. */
export const labelOf = (c, passage) => {
  const clause = c.unit || c.clause ? c.clause : clauseOf(passage, c.words);
  return displayLabel(getProvision(c.provision)) + unitPart(c) + clausePart({ clause });
};

/** A passage with the quoted words marked; `only` leaves out the rest of it. */
export function Marked({ text, words, only = false }) {
  const at = text.indexOf(words);
  if (at < 0) return text;
  const before = text.slice(0, at);
  const after = text.slice(at + words.length);
  return (
    <>
      {only ? (before && "… ") : before}
      <mark>{words}</mark>
      {only ? (after && " …") : after}
    </>
  );
}
