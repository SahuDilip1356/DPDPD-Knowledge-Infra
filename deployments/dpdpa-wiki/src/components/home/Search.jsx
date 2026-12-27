import React, { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useToday } from "../../lib/useToday";

/* The front page's search box (specs/plain-answers, AC8, AC9). The field has
   no name, so with scripts off the button opens the Act and sends nothing. */

const load = () => import("../../lib/search");

export default function Search() {
  const today = useToday();
  const input = useRef(null);
  const [typed, setTyped] = useState("");
  const [result, setResult] = useState(null); // null | { empty } | { failed } | { said, found }

  const submit = async (e) => {
    e.preventDefault();
    if (!typed.trim()) {
      setResult({ empty: true });
      input.current?.focus();
      return;
    }
    try {
      const { find, clip } = await load();
      setResult({ said: clip(typed), found: find(typed, today) });
    } catch {
      setResult({ failed: true });
    }
  };

  return (
    <>
      <form className="home-search" role="search" action="/act" onSubmit={submit}>
        <input
          ref={input} type="search" autoComplete="off" aria-label="Search questions, sections and terms"
          placeholder="My data was leaked" value={typed}
          onChange={(e) => setTyped(e.target.value)} onFocus={() => { load().catch(() => {}); }}
        />
        <button type="submit">Search</button>
      </form>
      <div className="home-results" role="status" aria-live="polite">
        {result?.empty && <p>Type a question, a section number or a term first.</p>}
        {result?.failed && <p>Search did not load. Try again, or <Link to="/act">browse the Act</Link>.</p>}
        {result?.found?.length === 0 && (
          <p>Nothing matches “{result.said}” yet. Try one main word, such as “consent”, or <Link to="/act">browse the Act</Link>.</p>
        )}
        {result?.found?.length > 0 && (
          <>
            <p>{result.found.length === 1 ? "1 result" : `${result.found.length} results`} for “{result.said}”</p>
            <ul>
              {result.found.map((r) => {
                const inside = <><span className="home-result-title">{r.title}</span><span className="home-result-note">{r.kind}. {r.note}</span></>;
                return <li key={r.to}>{r.to.startsWith("/#") ? <a href={r.to.slice(1)}>{inside}</a> : <Link to={r.to}>{inside}</Link>}</li>;
              })}
            </ul>
          </>
        )}
      </div>
    </>
  );
}
