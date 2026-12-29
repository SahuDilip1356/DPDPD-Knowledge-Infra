import React, { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { Link, useParams } from "react-router-dom";
import PublicShell from "../marketing/PublicShell";
import NotFound from "./NotFound";
import DraftNote from "../law/DraftNote";
import LawPanel, { citeLabel, passageLabel, passageId, passageText, PassageMeta } from "../law/LawPanel";
import { getAnswer, isDraft } from "../../data/answers";
import { citesOf, passageKey } from "../../lib/answer-passages";
import { STATUS, statusLines } from "../../lib/answers";
import { getProvision, displayLabel, routeFor } from "../../lib/law";
import { questionTitle } from "../../lib/questions";
import { useNarrow } from "../../lib/useNarrow";
import { usePageTitle } from "../../lib/usePageTitle";
import { useToday } from "../../lib/useToday";
import "../../styles/question.css";

/* /questions/<slug> — one question answered in plain words (specs/plain-answers).

   The prerendered page reads in full with scripts off: every label is a link
   to the whole passage at the foot of the page. Once hydrated, a label shows
   its passage in place instead. The words come from src/data/answers. */

export default function Question() {
  const { slug } = useParams();
  const record = getAnswer(slug);
  return record ? <Answer key={slug} record={record} /> : <NotFound />;
}

function Answer({ record }) {
  usePageTitle(questionTitle(record));
  const today = useToday();
  const narrow = useNarrow();
  const cites = citesOf(record);
  const [open, setOpen] = useState(null); // index into cites
  const [unfolded, setUnfolded] = useState(false); // narrow screens only
  const last = useRef(null);
  const labels = useRef([]);

  // On a narrow screen the passages fold away, unless the link asked for one;
  // on a wide one, and with scripts off, they are always open.
  // The panel closes when the layout changes, because it moves.
  useEffect(() => {
    if (narrow === null) return;
    setUnfolded(/^#law-/.test(window.location.hash));
    setOpen(null);
  }, [narrow]);

  const close = () => {
    const from = open ?? last.current;
    setOpen(null);
    if (from !== null) labels.current[from]?.focus();
  };
  useEffect(() => {
    if (open === null) return undefined;
    const onKey = (e) => { if (e.key === "Escape") close(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  });
  // Beside the answer, a long passage scrolls to the words it was opened for.
  useEffect(() => {
    if (open === null || narrow) return;
    const panel = document.getElementById("law-panel");
    const mark = panel?.querySelector("mark");
    if (mark) panel.scrollTop = Math.max(0, mark.offsetTop - 120);
  }, [open, narrow]);

  const choose = (e, i) => {
    if (narrow === null || e.metaKey || e.ctrlKey || e.shiftKey) return; // a plain link
    e.preventDefault();
    last.current = i;
    setOpen(open === i && narrow ? null : i);
  };
  const back = (e) => {
    if (narrow === null) return;
    e.preventDefault();
    const label = labels.current[last.current ?? 0];
    label?.scrollIntoView({ block: "center" });
    label?.focus({ preventScroll: true });
  };
  const panel = (i) => (
    <LawPanel
      cite={cites[i]} chosen={open !== null} narrow={narrow} today={today} onClose={close}
      // Unfold first, so the browser's own jump to the passage lands on it.
      onReadAll={() => flushSync(() => setUnfolded(true))}
    />
  );

  /** A sentence and its labels; the last word stays on a line with the first label. */
  let next = 0;
  const said = (part) => {
    const mine = (part.cites || []).map((c) => [c, next++]);
    const words = (t) => (part.link ? linked(t, part.link) : t);
    const cut = part.text.lastIndexOf(" ") + 1;
    const label = ([c, i]) => (
      <a
        key={i} className="law-cite" data-primary-action={i === 0 ? "" : undefined} href={`#${passageId(c)}`} ref={(el) => { labels.current[i] = el; }}
        onClick={(e) => choose(e, i)}
        {...(narrow === null ? {} : {
          role: "button", "aria-expanded": open === i, "aria-controls": "law-panel",
          onKeyDown: (e) => { if (e.key === " ") choose(e, i); }
        })}
      >{citeLabel(c)}</a>
    );
    return {
      text: (
        <>
          {part.strong && <><strong>{part.strong}</strong> </>}
          {words(mine.length ? part.text.slice(0, cut) : part.text)}
          {mine.length > 0 && <span className="nb">{part.text.slice(cut)} {label(mine[0])}</span>}
          {mine.slice(1).map((m) => <React.Fragment key={m[1]}> {label(m)}</React.Fragment>)}
        </>
      ),
      law: narrow && mine.some(([, i]) => i === open) ? panel(open) : null
    };
  };

  const shown = [...new Map(cites.map((c) => [passageKey(c), c])).values()].sort(inLawOrder);

  return (
    <PublicShell>
      <article className={`question${narrow === null ? "" : " is-ready"}`}>
        <header className="pub-container question-head">
          {isDraft(record.slug) && <DraftNote />}
          <p className="question-crumb"><Link to="/">All questions</Link></p>
          <h1>{record.question}</h1>
        </header>

        <div className="pub-container question-two">
          <div className="answer" id="answer">
            {record.sections.map((s) => (
              <section key={s.id} aria-labelledby={`${s.id}-h`}>
                <h2 id={`${s.id}-h`}>{s.heading}</h2>
                {s.blocks.map((b, i) => {
                  if (b.kind === "when") {
                    const lines = statusLines({ kind: b.status, record, section: s, block: b, today, lookup: getProvision, name: displayLabel });
                    if (!lines.length) return null;
                    return <p key={i} className="answer-state">{b.status !== "steps" && <><strong>{STATUS.answerLead}</strong> </>}{lines.join(" ")}</p>;
                  }
                  if (b.kind === "list") {
                    return (
                      <ul key={i} className="answer-list">
                        {b.items.map((item, j) => { const x = said(item); return <li key={j}>{x.text}{x.law}</li>; })}
                      </ul>
                    );
                  }
                  const x = said(b);
                  return <div key={i} className="answer-block"><p className={b.lead ? "answer-lead" : undefined}>{x.text}</p>{x.law}</div>;
                })}
              </section>
            ))}
          </div>
          <div className="question-side">{narrow === false && panel(open ?? 0)}</div>
        </div>

        <section className="question-law" aria-labelledby="law-h">
          <div className="pub-container">
            <h2 id="law-h">The law, word for word</h2>
            <p className="question-law-note">{record.law_note}</p>
            <details open={!narrow || unfolded} onToggle={(e) => { if (narrow) setUnfolded(e.currentTarget.open); }}>
              <summary>Show or hide the passages</summary>
              {shown.map((c) => (
                <article key={passageKey(c)} className="passage" id={passageId(c)} tabIndex={-1}>
                  <h3>{passageLabel(c)}</h3>
                  <p className="passage-meta"><PassageMeta cite={c} today={today} whole /></p>
                  <blockquote>{passageText(c)}</blockquote>
                  <p className="passage-links">
                    <Link to={routeFor(getProvision(c.provision))}>Open {displayLabel(getProvision(c.provision))} on the wiki</Link>
                    <a href="#answer" onClick={back}>Back to the answer</a>
                  </p>
                </article>
              ))}
            </details>
          </div>
        </section>
      </article>
    </PublicShell>
  );
}

/** The one official website an answer may name, as a link; its words stay as approved. */
function linked(text, { text: name, href }) {
  const at = text.indexOf(name);
  if (at < 0) return text;
  return <>{text.slice(0, at)}<a className="answer-out" href={href} rel="noopener noreferrer">{name}</a>{text.slice(at + name.length)}</>;
}

/** The Act, the Rules, then the Rules’ Schedules; then by number, then by sub-section or clause. */
function inLawOrder(a, b) {
  const kinds = ["section", "act-schedule", "rule", "rules-schedule"];
  const key = (c) => {
    const p = getProvision(c.provision);
    return [kinds.indexOf(p.kind), Number(p.number) || 0, Number(c.unit || 0), c.clause || ""];
  };
  const [x, y] = [key(a), key(b)];
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i];
  return a.unit ? 0 : x[3].localeCompare(y[3]);
}
