/* Page details of the plain answers, shared by the screen and the head tags. */
export const questionTitle = (record) => `${record.question} | DPDPA Wiki`;
/** The answer's own first sentences, so the description is approved wording too. */
export const questionDescription = (record) => record.sections[0].blocks.filter((b) => b.kind === "paragraph").map((b) => b.text).join(" ");

export const ORGANISATIONS_PATH = "/for-organisations";
export const ORGANISATIONS_TITLE = "The DPDP Act for organisations: situations, course and common questions | DPDPA Wiki";
export const ORGANISATIONS_DESCRIPTION =
  "Pick a situation, such as a data breach or a withdrawn consent, and read what the DPDP Act, 2023 and the DPDP Rules, 2025 say, in the gazette's words. With a free six-module course.";

export const HOME_TITLE = "Know what the law says about your data | DPDPA Wiki";
export const HOME_DESCRIPTION =
  "Ask about your personal data in your own words. You get the exact words of India's DPDP Act, 2023 and DPDP Rules, 2025, with a plain answer first where one is ready.";
