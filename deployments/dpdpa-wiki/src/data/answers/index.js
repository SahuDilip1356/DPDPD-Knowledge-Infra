/* The plain answers (specs/plain-answers). One file per question; passages.json
   is written by scripts/build-answer-passages.mjs. */
import deleteMyData from "./delete-my-data.json";
import personalDataBreach from "./personal-data-breach.json";

/** The first one is the sample on the front page. */
export const ANSWERS = [personalDataBreach, deleteMyData];
export const answerRoute = (slug) => `/questions/${slug}`;
export const getAnswer = (slug) => ANSWERS.find((a) => a.slug === slug) || null;
/** Shown as a draft, and not listed by search engines: true until its wording is approved. */
export const isDraft = (slug) => __DRAFT_ANSWERS__.includes(slug);
