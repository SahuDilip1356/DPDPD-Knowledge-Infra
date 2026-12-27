import React from "react";
import { Link } from "react-router-dom";
import { getProvision, displayLabel, routeFor, commencement } from "../../lib/law";
import { passageKey } from "../../lib/answer-passages";
import passages from "../../data/answers/passages.json";

/* The law behind a sentence of a plain answer (specs/plain-answers, AC4). */

const unitPart = (c) => (c.unit ? `(${c.unit})` : "");
const clausePart = (c) => (c.clause ? `(${c.clause})` : "");

/** "Section 8(6)", "Rule 7(1)(b)". */
export const citeLabel = (c) => displayLabel(getProvision(c.provision)) + unitPart(c) + clausePart(c);
/** The passage a citation opens: "Rule 7(1)" for Rule 7(1)(b). */
export const passageLabel = (c) => displayLabel(getProvision(c.provision)) + (c.unit ? unitPart(c) : clausePart(c));
/** The anchor of that passage at the foot of the page. */
export const passageId = (c) => `law-${passageKey(c).replace(/[()]+/g, "-").replace(/-$/, "")}`;
export const passageText = (c) => passages[passageKey(c)];

/** "Intimation of personal data breach. Applies from 13 May 2027." */
export function PassageMeta({ cite, today }) {
  const p = getProvision(cite.provision);
  return <>{p.title}. {commencement(p, today)?.label ?? "Start date still being checked"}.</>;
}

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

/**
 * Beside the answer on a wide screen, with the whole passage; under its
 * sentence on a narrow one, with the quoted words and a link to the rest.
 */
export default function LawPanel({ cite, chosen, narrow, today, onClose, onReadAll }) {
  const p = getProvision(cite.provision);
  return (
    <aside className={`law-panel${narrow ? " law-panel-inline" : ""}`} id="law-panel" aria-label="The law’s words" aria-live="polite">
      {!narrow && !chosen && <p className="law-panel-hint">Choose any blue label to see the words of law behind that sentence.</p>}
      <h3 className="law-panel-h">{citeLabel(cite)}</h3>
      <p className="law-panel-meta"><PassageMeta cite={cite} today={today} /></p>
      <blockquote><Marked text={passageText(cite)} words={cite.words} only={narrow} /></blockquote>
      <p className="law-panel-links">
        {narrow
          ? <a href={`#${passageId(cite)}`} onClick={onReadAll}>Read all of {passageLabel(cite)}</a>
          : <Link to={routeFor(p)}>Open {displayLabel(p)} on the wiki</Link>}
        {chosen && <button type="button" className="law-panel-close" onClick={onClose}>Close</button>}
      </p>
    </aside>
  );
}
