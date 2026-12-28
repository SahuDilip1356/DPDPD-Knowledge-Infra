/* What a page needs to point at a plain answer, without loading any answer's text. */
export const answerRoute = (slug) => `/questions/${slug}`;
/** Shown as a draft, and not listed by search engines: true until its wording is approved. */
export const isDraft = (slug) => __DRAFT_ANSWERS__.includes(slug);
