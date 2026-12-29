import React, { useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import PublicShell from "../marketing/PublicShell";
import Search from "../home/Search";
import WhenBand from "../law/WhenBand";
import { Marked, labelOf } from "../law/Marked";
import DraftNote from "../law/DraftNote";
import { cards, sample } from "virtual:answers";
import { answerRoute, isDraft } from "../../data/answers/links";
import { QUESTIONS } from "../../data/homeContent";
import { getProvision, displayLabel, routeFor, listGlossary } from "../../lib/law";
import { passageStatus } from "../../lib/answers";
import { HOME_TITLE } from "../../lib/questions";
import { oldLinkTarget } from "../../lib/old-links";
import { usePageTitle } from "../../lib/usePageTitle";
import { useToday } from "../../lib/useToday";
import "../../styles/home.css";
import "../../styles/front.css";

/* / — the public's way in (specs/plain-answers, AC1): a search box and six
   everyday questions. What the page offered organisations is at
   /for-organisations; links to its old sections are forwarded there. */

/** The first sentence of an answer with the law it rests on, so the sample is approved wording. */
function Sample() {
  const today = useToday();
  const { cite, passage } = sample;
  const p = getProvision(cite.provision);
  return (
    <div className="home-sample">
      {isDraft(sample.slug) && <DraftNote />}
      <h2>Every answer shows its source</h2>
      <p className="home-sample-say">{sample.text}</p>
      <blockquote><Marked text={passage} words={cite.words} /></blockquote>
      <p className="home-sample-src">{labelOf(cite, passage)} of the Act. {passageStatus(p, today, cite)}</p>
    </div>
  );
}

function Question({ q }) {
  if (q.answer) {
    return (
      <Link to={answerRoute(q.answer)} className="is-answered">
        <span className="home-q">{cards.find((c) => c.slug === q.answer).question}</span>
        <span className="home-q-note">Answered in plain words</span>
      </Link>
    );
  }
  const p = getProvision(q.opens);
  return (
    <Link to={routeFor(p)}>
      <span className="home-q">{q.text}</span>
      <span className="home-q-note">Opens {displayLabel(p)} in the law’s words</span>
    </Link>
  );
}

export default function Home() {
  usePageTitle(HOME_TITLE);
  const navigate = useNavigate();
  const { hash } = useLocation(); // also changes when an old link is opened from this page
  useEffect(() => {
    const to = oldLinkTarget(hash);
    if (to) navigate(to, { replace: true });
  }, [hash, navigate]);

  return (
    <PublicShell>
      <section className="home-hero">
        <div className="pub-container home-hero-inner">
          <div className="home-ask">
            <h1>Know what the law says about your data</h1>
            <p className="home-sub">Ask in your own words. You get the exact words of law, with a plain answer first where one is ready.</p>
            <Search />
          </div>
          <Sample />
          <div className="home-list">
            <h2>Questions people ask</h2>
            <ul className="home-questions">
              {QUESTIONS.map((q) => <li key={q.answer || q.opens}><Question q={q} /></li>)}
            </ul>
          </div>
        </div>
      </section>

      <WhenBand />

      <section className="home-more">
        <div className="pub-container home-more-inner">
          <div>
            <h2>Read the law itself</h2>
            <ul>
              <li><Link to="/act">The Act, with a map of its chapters</Link></li>
              <li><Link to="/rules">The Rules, each with its start date</Link></li>
              <li><Link to="/glossary">The glossary: {listGlossary().length} terms the Act and Rules define</Link></li>
            </ul>
          </div>
          <div>
            <h2>If you run an organisation</h2>
            <ul>
              <li><Link to="/for-organisations">What the law asks of you, by situation</Link></li>
              <li><Link to="/learn">The six-module course</Link></li>
            </ul>
          </div>
        </div>
      </section>
    </PublicShell>
  );
}
