/* Page details of the plain answers, shared by the screen and the head tags. */
export const questionTitle = (record) => `${record.question} | DPDPA Wiki`;
/** The answer's own first sentences, so the description is approved wording too. */
export const questionDescription = (record) => record.sections[0].blocks.filter((b) => b.kind === "paragraph").map((b) => b.text).join(" ");
