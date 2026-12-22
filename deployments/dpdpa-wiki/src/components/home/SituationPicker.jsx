import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getProvision, displayLabel, routeFor, commencement } from "../../lib/law";
import { useToday } from "../../lib/useToday";
import lines from "../../data/law/situation-lines.json";
import data from "../../data/law/situations.json";

/* The home page's way in (spec wiki-v2-question-first, AC1, AC2, AC4).

   Every situation is prerendered as its own section, so the page reads in full
   with scripts off, and the links above them jump to each one. Once the page
   has hydrated, the links become buttons and only the chosen section shows.
   Each line is one whole numbered sub-section, read from the law file, so the
   page never cuts the gazette's words (scripts/check-citations.mjs checks that
   every named sub-section exists). */

function LawLine({ line, today }) {
  const p = getProvision(line.provision);
  const badge = commencement(p, today);
  const quote = lines[`${line.provision}(${line.unit})`];
  return (
    <li className="sit-line">
      <p className="sit-cite">
        <Link to={routeFor(p)}>{`${displayLabel(p)}(${line.unit})`}</Link>
        <span className="sit-title">{p.title}</span>
      </p>
      <blockquote className="sit-quote"><mark>{quote}</mark></blockquote>
      {badge && <p className="sit-when">{badge.label}</p>}
    </li>
  );
}

export default function SituationPicker() {
  const today = useToday();
  const { situations } = data;
  const [ready, setReady] = useState(false);
  const [sel, setSel] = useState(situations[0].id);
  useEffect(() => {
    // A link to /#sit-<id> opens on that situation, not the first one.
    const id = window.location.hash.replace(/^#sit-/, "");
    const found = situations.some((s) => s.id === id);
    if (found) setSel(id);
    setReady(true);
    // The other panels hide once hydrated, so the browser's jump to the anchor
    // lands too low: bring the picker back into view.
    if (found) requestAnimationFrame(() => document.getElementById("sit-list")?.scrollIntoView({ block: "start" }));
  }, [situations]);

  return (
    <div className="sit">
      <p className="sit-kicker" id="sit-list">Situations people bring to us</p>
      {ready ? (
        <div className="sit-chips" role="group" aria-labelledby="sit-list">
          {situations.map((s) => (
            <button
              key={s.id}
              type="button"
              className="sit-chip"
              aria-pressed={s.id === sel ? "true" : "false"}
              aria-controls={`sit-${s.id}`}
              onClick={() => {
                setSel(s.id);
                // Keep the address in step, so a picked situation can be shared.
                window.history.replaceState(window.history.state, "", `#sit-${s.id}`);
                // On a phone the answer sits below the buttons: bring it into view.
                requestAnimationFrame(() => {
                  const el = document.getElementById(`sit-${s.id}`);
                  if (el && el.getBoundingClientRect().top > window.innerHeight - 160) el.scrollIntoView({ block: "start" });
                });
              }}
            >{s.label}</button>
          ))}
        </div>
      ) : (
        <ul className="sit-chips" aria-labelledby="sit-list">
          {situations.map((s) => (
            <li key={s.id}><a className="sit-chip" href={`#sit-${s.id}`}>{s.label}</a></li>
          ))}
        </ul>
      )}

      <div className="sit-panels">
        {situations.map((s) => (
          <section
            key={s.id}
            id={`sit-${s.id}`}
            className="sit-panel"
            aria-labelledby={`sit-${s.id}-h`}
            hidden={ready && s.id !== sel}
          >
            <h2 id={`sit-${s.id}-h`} className="sit-h">{s.label}</h2>
            {data.questions_approved && (
              <p className="sit-q"><span className="sit-q-lead">The question behind it: </span>{s.question}</p>
            )}
            <ol className="sit-lines">
              {s.lines.map((l, i) => <LawLine key={i} line={l} today={today} />)}
            </ol>
          </section>
        ))}
      </div>
      <p className="sit-source">
        Quoted from the Gazette of India: the Digital Personal Data Protection Act, 2023 and the
        Digital Personal Data Protection Rules, 2025. These are the main lines, not the whole
        law: open each provision for the rest. The Act's own start dates are still being
        checked against the notification, so its sections carry no date here. Not legal advice.
      </p>
    </div>
  );
}
