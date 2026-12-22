import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { CHAPTERS, getProvision, displayLabel, routeFor } from "../../lib/law";
import { readerFor } from "../../lib/reader";

/* The Act as a map (spec wiki-v2-question-first, AC10): nine chapters, every
   section one step away. Without scripts every section is a link to its page.
   Once hydrated, the sections become buttons and picking one shows its title,
   how many of our draft answers cite it and what it is read with. */

function SectionPanel({ p, panelRef }) {
  const r = readerFor(p.label);
  return (
    <div className="map-panel" aria-live="polite" ref={panelRef}>
      <p className="map-panel-kicker">{displayLabel(p)}</p>
      <h2 className="map-panel-title">{p.title}</h2>
      <p className="map-panel-n">
        {r ? `Cited in ${r.answer_count} of our draft ${r.answer_count === 1 ? "answer" : "answers"}, not yet legally reviewed.` : "None of our draft answers cites it yet."}
      </p>
      {r?.read_with.length > 0 && (
        <>
          <p className="map-panel-sub">Read it with</p>
          <ul className="map-panel-list">
            {r.read_with.map((w) => {
              const q = getProvision(w.provision);
              return <li key={w.provision}><Link to={routeFor(q)}>{displayLabel(q)}</Link> {q.title}</li>;
            })}
          </ul>
        </>
      )}
      <Link className="map-panel-go" to={routeFor(p)}>Read {displayLabel(p)}</Link>
    </div>
  );
}

export default function ActMap() {
  const [ready, setReady] = useState(false);
  const [sel, setSel] = useState("S8");
  const [picked, setPicked] = useState(0);
  const panelRef = useRef(null);
  useEffect(() => setReady(true), []);
  // On a phone the panel sits below the chapters: bring it into view after a pick,
  // without smooth scrolling, and only when it is off-screen.
  useEffect(() => {
    if (!picked || !panelRef.current) return;
    const r = panelRef.current.getBoundingClientRect();
    if (r.top > window.innerHeight || r.bottom < 0) panelRef.current.scrollIntoView({ block: "nearest" });
  }, [picked]);
  const chapters = CHAPTERS.map((c) => ({
    ...c,
    sections: Array.from({ length: c.to - c.from + 1 }, (_, i) => getProvision(`S${c.from + i}`)).filter(Boolean),
  }));

  return (
    <section className="map" aria-labelledby="map-h">
      <h2 id="map-h" className="sr-only">Map of the Act</h2>
      <div className="map-grid">
        {chapters.map((c) => (
          <div key={c.numeral} className="map-ch">
            <p className="map-ch-num">{`Chapter ${c.numeral}`}</p>
            <h3 className="map-ch-title">{c.title}</h3>
            <ul className="map-chips">
              {c.sections.map((p) => (
                <li key={p.label}>
                  {ready ? (
                    <button
                      type="button"
                      className="map-chip"
                      aria-pressed={p.label === sel ? "true" : "false"}
                      onClick={() => { setSel(p.label); setPicked((n) => n + 1); }}
                    >{p.number}<span className="sr-only">{` ${p.title}`}</span></button>
                  ) : (
                    <Link className="map-chip" to={routeFor(p)}>{p.number}<span className="sr-only">{` ${p.title}`}</span></Link>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      {ready && <SectionPanel p={getProvision(sel)} panelRef={panelRef} />}
    </section>
  );
}
