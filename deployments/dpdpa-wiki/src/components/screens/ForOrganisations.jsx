import React, { useEffect } from "react";
import { Link } from "react-router-dom";
import PublicShell from "../marketing/PublicShell";
import { HERO, JOURNEYS, RESOURCES, COURSE, READINESS, FAQ, TRUST, CAPTURE } from "../../data/homeContent";
import { listModules } from "../../lib/modules";
import { PRIVACY, PRIVACY_PATH, DPO_EMAIL } from "../../data/privacyNotice";
import SituationPicker from "../home/SituationPicker";
import SubscribeForm from "../home/SubscribeForm";
import { usePageTitle } from "../../lib/usePageTitle";
import { ORGANISATIONS_TITLE } from "../../lib/questions";
import "../../styles/home.css";

/* /for-organisations — what the front page offered organisations before
   specs/plain-answers, moved whole: situations, journeys, core material,
   course, assessment, common questions and the checklist form. */
export default function ForOrganisations() {
  usePageTitle(ORGANISATIONS_TITLE);
  // The situation picker handles #sit-…. For these two, the jump waits until
  // the picker above has folded to one situation: made sooner, it lands far
  // below the section. Instant, so nothing moves under a scroll in progress.
  useEffect(() => {
    if (!/^#(assessment|checklist)$/.test(window.location.hash)) return undefined;
    let frame = requestAnimationFrame(() => {
      frame = requestAnimationFrame(() => {
        document.getElementById(window.location.hash.slice(1))?.scrollIntoView({ block: "start", behavior: "instant" });
      });
    });
    return () => cancelAnimationFrame(frame);
  }, []);

  // Authored module titles win over the fallback list once the files exist.
  const authored = listModules();
  const course = COURSE.map((c) => {
    const m = authored.find((x) => x.slug === c.slug);
    return m ? { ...c, title: m.title, blurb: m.summary || c.blurb } : c;
  });
  // FAQPage structured data is emitted into the HTML by the prerender step
  // (see lib/seo.js), so it is present before any script runs. Injecting it
  // again here would duplicate the block for anyone with JavaScript on.

  return (
    <PublicShell>
      {/* ── Hero: a situation in, the law out (spec wiki-v2-question-first) ── */}
      <section className="hero">
        <div className="pub-container hero-inner">
          <div className="hero-copy">
            <h1 className="hero-title">{HERO.title}</h1>
            <p className="hero-sub">{HERO.subtitle}</p>
            <p className="hero-alt">
              <Link to={HERO.primaryCta.href}>{HERO.primaryCta.label}</Link>
              <span aria-hidden="true"> · </span>
              <Link to={HERO.secondaryCta.href}>{HERO.secondaryCta.label}</Link>
            </p>
          </div>
          <SituationPicker />
        </div>
      </section>

      {/* ── Journeys ─────────────────────────────────────────────── */}
      <section className="pub-section" aria-labelledby="journeys-h">
        <div className="pub-container">
          <p className="pub-eyebrow">Start where you are</p>
          <h2 id="journeys-h" className="pub-h2">Popular journeys</h2>
          <div className="journeys">
            {JOURNEYS.map((j) => (
              <Link key={j.id} to={j.href} className="journey">
                <h3 className="journey-label">{j.label}</h3>
                <p className="journey-lede">{j.lede}</p>
                <span className="journey-step">{j.firstStep} <span aria-hidden="true">→</span></span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* ── Resources ────────────────────────────────────────────── */}
      <section className="pub-section pub-section-alt" aria-labelledby="res-h">
        <div className="pub-container">
          <p className="pub-eyebrow">Reference</p>
          <h2 id="res-h" className="pub-h2">The core material</h2>
          <div className="resources">
            {RESOURCES.map((r) => (
              <Link key={r.title} to={r.href} className="resource">
                <div className="resource-top">
                  <h3 className="resource-title">{r.title}</h3>
                  <span className="resource-meta">{r.meta}</span>
                </div>
                <p className="resource-desc">{r.description}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* ── The course ───────────────────────────────────────────── */}
      <section className="pub-section" aria-labelledby="course-h">
        <div className="pub-container">
          <p className="pub-eyebrow">The course</p>
          <h2 id="course-h" className="pub-h2">Six modules, from the basics to your business</h2>
          <p className="pub-lede">Read them in order. Each one ends with a short self-test and a link to the next.</p>
          <ol className="course">
            {course.map((m, i) => (
              <li key={m.slug} className="course-item">
                <Link to={`/learn/${m.slug}`} className="course-link">
                  <span className="course-num" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
                  <span className="course-body">
                    <span className="course-title">{m.title}</span>
                    <span className="course-blurb">{m.blurb}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* ── Readiness: SaralPrivacy owns the assessment ───────────── */}
      <section className="pub-section pub-section-alt" id="assessment" aria-labelledby="ready-h">
        <div className="pub-container">
          <p className="pub-eyebrow">{READINESS.eyebrow}</p>
          <h2 id="ready-h" className="pub-h2">{READINESS.title}</h2>
          <p className="pub-lede">{READINESS.body}</p>
          <a className="pub-btn pub-btn-primary" href={READINESS.cta.href} rel="noopener">{READINESS.cta.label}</a>
        </div>
      </section>

      {/* ── Trust ────────────────────────────────────────────────── */}
      <section className="trust" aria-labelledby="trust-h">
        <div className="pub-container trust-inner">
          <h2 id="trust-h" className="trust-claim">{TRUST.reviewNote}</h2>
          <dl className="trust-points">
            {TRUST.points.map((p) => (
              <div key={p.label} className="trust-point">
                <dt>{p.label}</dt>
                <dd>{p.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      {/* ── FAQ ──────────────────────────────────────────────────── */}
      <section className="pub-section" aria-labelledby="faq-h">
        <div className="pub-container">
          <p className="pub-eyebrow">Common questions</p>
          <h2 id="faq-h" className="pub-h2">What people ask first</h2>
          <div className="faq">
            {FAQ.map((item) => (
              <article key={item.q} className="faq-item">
                <h3 className="faq-q">{item.q}</h3>
                <p className="faq-a">{item.a}</p>
                {item.cite && (
                  <p className="faq-cite"><Link to={item.cite}>Read the provision →</Link></p>
                )}
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* ── Capture ──────────────────────────────────────────────── */}
      <section className="capture" id="checklist" aria-labelledby="cap-h">
        <div className="pub-container capture-inner">
          <div>
            <h2 id="cap-h" className="capture-title">{CAPTURE.title}</h2>
            <p className="capture-body">{CAPTURE.body}</p>
          </div>
          <div>
            <SubscribeForm intent="checklist" />
            <p className="capture-notice">
              {PRIVACY.formNotice.lead} <a href={`mailto:${DPO_EMAIL}`}>{DPO_EMAIL}</a>.{" "}
              <Link to={PRIVACY_PATH}>{PRIVACY.formNotice.link}</Link>
            </p>
          </div>
        </div>
      </section>
    </PublicShell>
  );
}
