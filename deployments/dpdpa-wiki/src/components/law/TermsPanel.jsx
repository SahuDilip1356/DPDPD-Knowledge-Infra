import React from "react";
import { Link } from "react-router-dom";
import { termsUsedBy } from "../../lib/law";

/* The defined terms a provision uses, each with its definition as gazetted
   (spec wiki-v2-question-first, AC6). Native <details>, so it works the same
   with scripts off. No terms, no panel. */
export default function TermsPanel({ provision }) {
  const terms = termsUsedBy(provision);
  if (!terms.length) return null;
  return (
    <section className="law-terms" aria-labelledby="terms-h">
      <h2 id="terms-h" className="law-h2">Words this provision uses</h2>
      <p className="law-terms-lede">Each is defined in the law. Open one to read its definition.</p>
      <ul className="law-terms-list">
        {terms.map((g) => (
          <li key={g.slug}>
            <details className="law-term">
              <summary>{g.term}</summary>
              <p className="law-term-clause">{g.clause}</p>
              <p className="law-term-def">{g.definition}</p>
              <p className="law-term-more"><Link to={`/glossary/${g.slug}`}>The term on its own page</Link></p>
            </details>
          </li>
        ))}
      </ul>
    </section>
  );
}
