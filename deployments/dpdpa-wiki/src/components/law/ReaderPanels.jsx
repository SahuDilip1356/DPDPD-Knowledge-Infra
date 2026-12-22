import React from "react";
import { Link } from "react-router-dom";
import { getProvision, displayLabel, routeFor } from "../../lib/law";
import { readerFor } from "../../lib/reader";

/* "Read it with" and "Questions it answers" (spec wiki-v2-question-first, AC7,
   AC8). Read it with counts citations in our draft answers, which are not yet
   legally reviewed; questions show only once cleared in reviewed-questions.json.
   Each panel is left out when there is nothing to show. */
export default function ReaderPanels({ provision }) {
  const r = readerFor(provision.label);
  if (!r) return null;
  return (
    <>
      {r.read_with.length > 0 && (
        <section className="law-readwith" aria-labelledby="readwith-h">
          <h2 id="readwith-h" className="law-h2">Read it with</h2>
          <p className="law-reader-lede">The provisions most often cited together with this one in our draft answers, which are not yet legally reviewed.</p>
          <ul className="law-readwith-list">
            {r.read_with.map((w) => {
              const p = getProvision(w.provision);
              return (
                <li key={w.provision}>
                  <Link to={routeFor(p)}>{displayLabel(p)}</Link> {p.title}
                  <span className="law-readwith-n"> · cited together in {w.count} draft answers</span>
                </li>
              );
            })}
          </ul>
        </section>
      )}
      {r.questions.length > 0 && (
        <section className="law-questions" aria-labelledby="q-h">
          <h2 id="q-h" className="law-h2">Questions it answers</h2>
          <p className="law-reader-lede">Reviewed questions whose answers rest on this provision:</p>
          <ul>
            {r.questions.map((q) => <li key={q}>{q}</li>)}
          </ul>
        </section>
      )}
    </>
  );
}
