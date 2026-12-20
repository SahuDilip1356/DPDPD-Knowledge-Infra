import React from "react";
import { Link } from "react-router-dom";
import PublicShell from "../marketing/PublicShell";
import { PRIVACY, DPO_EMAIL } from "../../data/privacyNotice";
import { usePageTitle } from "../../lib/usePageTitle";
import "../../styles/law.css";

/** A line of the notice, with the DPO address turned into a mail link. */
function Text({ children }) {
  const parts = String(children).split(DPO_EMAIL);
  return parts.map((part, i) => (
    <React.Fragment key={i}>
      {part}
      {i < parts.length - 1 && <a href={`mailto:${DPO_EMAIL}`}>{DPO_EMAIL}</a>}
    </React.Fragment>
  ));
}

/* /privacy — what DPDPA Wiki does with personal data. The words live in
   src/data/privacyNotice.js, shared with the notice at the checklist form. */
export default function Privacy() {
  usePageTitle(PRIVACY.title);

  return (
    <PublicShell>
      <article className="law">
        <header className="law-head">
          <div className="law-wrap">
            <nav className="law-crumbs" aria-label="Breadcrumb">
              <Link to="/">Home</Link>
              <span aria-hidden="true">›</span>
              <span aria-current="page">{PRIVACY.heading}</span>
            </nav>
            <h1 className="law-title">{PRIVACY.heading}</h1>
            <p className="law-lede">{PRIVACY.version}</p>
          </div>
        </header>

        <div className="law-wrap law-main privacy">
          {PRIVACY.sections.map((s) => (
            <section key={s.id} id={s.id} aria-labelledby={`${s.id}-h`}>
              <h2 id={`${s.id}-h`}>{s.heading}</h2>
              {s.table && (
                <table className="privacy-table">
                  <thead>
                    <tr>{s.table.head.map((h) => <th key={h} scope="col">{h}</th>)}</tr>
                  </thead>
                  <tbody>
                    {s.table.rows.map((r) => (
                      <tr key={r[0]}>{r.map((c) => <td key={c}>{c}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              )}
              {(s.paras || []).map((p) => <p key={p}><Text>{p}</Text></p>)}
              {s.list && <ul>{s.list.map((l) => <li key={l}>{l}</li>)}</ul>}
              {(s.after || []).map((p) => <p key={p}><Text>{p}</Text></p>)}
            </section>
          ))}
        </div>
      </article>
    </PublicShell>
  );
}
