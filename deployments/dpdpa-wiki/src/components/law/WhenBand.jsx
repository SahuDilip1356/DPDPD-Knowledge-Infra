import React from "react";
import { Link } from "react-router-dom";
import { displayLabel, routeFor } from "../../lib/law";
import { ruleStartDates } from "../../lib/when";
import { useToday } from "../../lib/useToday";

/* What applies when (spec wiki-v2-question-first, AC11): the Rules' start dates
   from the law file, and which Rules and Schedules start on each. The Act's
   sections carry no date here, because none is verified yet. */

export default function WhenBand({ headingLevel = 2 }) {
  const today = useToday();
  const H = `h${headingLevel}`;
  const dates = ruleStartDates(today);
  return (
    <section className="when" aria-labelledby="when-h">
      <div className="pub-container">
        <H id="when-h" className="when-h">What applies when</H>
        <p className="when-lede">
          The Rules start in steps. These are the dates set in the Rules themselves; the Act's own
          start dates are still being checked against the notification.
        </p>
        <ol className="when-steps">
          {dates.map((d) => (
            <li key={d.iso} className={`when-step ${d.inForce ? "when-in-force" : "when-future"}`}>
              <p className="when-date">
                {d.date} · {d.inForce ? "in force" : `${d.days} ${d.days === 1 ? "day" : "days"} to go`}
              </p>
              <ul className="when-items">
                {d.items.map((p) => (
                  <li key={p.label}><Link to={routeFor(p)}>{displayLabel(p)}</Link> {p.title}</li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
