import React from "react";
import { Link } from "react-router-dom";
import { getProvision, displayLabel, routeFor } from "../../lib/law";
import { passageStatus, wholePassageStatus } from "../../lib/answers";
import { passageKey } from "../../lib/answer-passages";
import { Marked, labelOf, unitPart, clausePart } from "./Marked";
import passages from "../../data/answers/passages.json";

/* The law behind a sentence of a plain answer (specs/plain-answers, AC4). */

export const citeLabel = (c) => labelOf(c, passageText(c));
/** The passage a citation opens: "Rule 7(1)" for Rule 7(1)(b). */
export const passageLabel = (c) => displayLabel(getProvision(c.provision)) + (c.unit ? unitPart(c) : clausePart(c));
/** The anchor of that passage at the foot of the page. */
export const passageId = (c) => `law-${passageKey(c).replace(/[()]+/g, "-").replace(/-$/, "")}`;
export const passageText = (c) => passages[passageKey(c)];

/** "Intimation of personal data breach. Applies from 13 May 2027."; `whole` where the full passage is shown, not only the quoted words. */
export function PassageMeta({ cite, today, whole = false }) {
  const p = getProvision(cite.provision);
  return <>{p.title}. {(whole ? wholePassageStatus : passageStatus)(p, today, cite)}</>;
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
      <p className="law-panel-meta"><PassageMeta cite={cite} today={today} whole={!narrow} /></p>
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
