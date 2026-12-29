/* The plain answers (specs/plain-answers). One file per question; passages.json
   is written by scripts/build-answer-passages.mjs. */
import complain from "./complain.json";
import deleteMyData from "./delete-my-data.json";
import personalDataBreach from "./personal-data-breach.json";
import seeMyData from "./see-my-data.json";
import takeBackConsent from "./take-back-consent.json";

/** In the order of the front page's questions. The front page and search read virtual:answers instead. */
export const ANSWERS = [personalDataBreach, deleteMyData, takeBackConsent, seeMyData, complain];
export const getAnswer = (slug) => ANSWERS.find((a) => a.slug === slug) || null;
export { answerRoute, isDraft } from "./links.js";
