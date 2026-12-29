import React from "react";
import { Link } from "react-router-dom";
import { displayLabel, routeFor } from "../../lib/law";
import { ruleStartDates } from "../../lib/when";
import { useToday } from "../../lib/useToday";

/* What applies when (specs/plain-answers, AC1, AC7): the Rules' start dates
   from the law file. It says whether each has started and never counts days.
   The Act's sections start on the same three days, each shown on its own page. */

/** What starts on each day, in a few words; a new date shows its Rules alone. */
const ABOUT = {
  "2025-11-13": "How the Board is set up and how it works.",
  "2026-11-13": "Registration and duties of Consent Managers.",
  "2027-05-13": "The rest, including notices, breaches, children’s data and your rights."
};

/** `full` also lists every Rule and Schedule under its date, for the Act page. */
export default function WhenBand({ full = false }) {
  const today = useToday();
  return (
    <section className="when" id="when" aria-labelledby="when-h">
      <div className="pub-container">
        <h2 id="when-h" className="when-h">What applies when</h2>
        <p className="when-lede">The Rules start in three steps. The sections of the Act start on the same three dates. Each section's page shows its own.</p>
        <ol className="when-steps">
          {ruleStartDates(today).map((d) => (
            <li key={d.iso}>
              <h3 className="when-date">{d.date}</h3>
              <p className="when-state">{d.inForce ? "In force" : "Not in force yet"}</p>
              <p>{d.rules}. {ABOUT[d.iso]}</p>
              {full && (
                <ul className="when-items">
                  {d.items.map((p) => <li key={p.label}><Link to={routeFor(p)}>{displayLabel(p)}</Link> {p.title.replace(`${displayLabel(p)} `, "")}</li>)}
                </ul>
              )}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
