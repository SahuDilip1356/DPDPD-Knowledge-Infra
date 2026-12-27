/**
 * The DPDPA Wiki privacy notice: one source for the short notices at the
 * checklist form (SubscribeForm.jsx, on /for-organisations) and the Ask box
 * (AskIntelligence.jsx), and the full notice at /privacy (Privacy.jsx).
 *
 * 1.0 approved by Dilip on 2026-12-19 (specs/wiki-privacy-notice/evals.md).
 * 1.1 adds Ask: approved by Dilip on 2026-12-27 (specs/ask-restart/evals.md).
 * Change a word here and the version must change too: a sign-up records the
 * version its person saw (src/lib/subscribe.js).
 *
 * Legal claims are checked against src/data/law/provisions.json; the citation
 * gate (scripts/check-citations.mjs) holds every section cited here to `cites`.
 * No "applies from" date is given for any section: the Act's commencement
 * notification is not in the verified sources.
 *
 * Keep this file free of imports: the citation gate and a test load copies of
 * it from outside the project.
 */

export const NOTICE_VERSION = "wiki-privacy-1.1";
export const NOTICE_DATE = "27 December 2026";
export const PRIVACY_PATH = "/privacy";
export const DPO_EMAIL = "dpo@saralprivacy.com";

export const PRIVACY = {
  title: "Privacy notice | DPDPA Wiki",
  heading: "Privacy notice",
  description:
    "Who holds the personal data DPDPA Wiki collects, why, where it is stored, how long it is kept, and how to withdraw consent, see or erase your data, or complain.",
  version: `Version ${NOTICE_VERSION.replace("wiki-privacy-", "")}, ${NOTICE_DATE}`,
  // Every section label the notice may cite.
  cites: ["S6", "S11", "S12", "S13", "S14"],

  // The short notice under the checklist form. Rendered as
  // lead + " " + DPO_EMAIL link + ". " + link to /privacy.
  formNotice: {
    lead:
      "The checklist isn't ready yet. Leave your email address and we'll send it once, when it is. " +
      "Saral Privacy keeps your address, the page you signed up on and the time in our database in Mumbai, " +
      "and deletes them once the checklist is sent, or after 12 months at the latest. " +
      "To withdraw, see or delete your data, or raise a complaint, email",
    link: "Privacy notice"
  },

  // The short notice under the Ask box. Rendered as lead + " " + link to /privacy.
  askNotice: {
    lead:
      "Please leave out names and other personal details. Saral Privacy uses your question to answer it and to see what people ask, " +
      "and deletes our copy within 30 days. It goes to OpenAI to write the answer. OpenAI may keep its own copy for up to 30 days, or longer in some cases, " +
      "and may process it outside India. By sending a question, you agree to this.",
    link: "Privacy notice"
  },

  sections: [
    {
      id: "who",
      heading: "Who we are",
      paras: [
        "DPDPA Wiki is published by Saral Privacy. For everything on this page, Saral Privacy is the Data Fiduciary: we decide why and how your personal data is used. Our Data Protection Officer is Dilip Sahu, at dpo@saralprivacy.com."
      ]
    },
    {
      id: "reading",
      heading: "If you only read the site",
      paras: [
        "You don't sign in, and we set no cookies. Each time a page loads, your IP address and browser details reach Vercel, which hosts the site, and Google Fonts, which serves the typefaces. We don't keep those details ourselves. Your self-test answers stay in your own browser; clearing your browser data removes them."
      ]
    },
    {
      id: "checklist",
      heading: "If you ask for the checklist",
      table: {
        head: ["What we keep", "Why"],
        rows: [
          ["Your email address", "To send you the checklist once, when it is ready"],
          [
            "The page you signed up on, the time, and the version of this notice you saw",
            "To record when and where you agreed, and to what"
          ]
        ]
      },
      paras: [
        "We rely on your consent, which you give by pressing \u201cAdd me to the list\u201d after reading the notice at the form. We send nothing else unless you ask."
      ]
    },
    {
      id: "ask",
      heading: "If you use Ask",
      table: {
        head: ["What we use", "Why"],
        rows: [
          ["Your question, the time you sent it, and which provisions answered it", "To answer you, and to see what people ask"],
          ["Your IP address", "To limit how many questions one visitor can send"]
        ]
      },
      paras: [
        "We rely on your consent, which you give by sending a question after reading the notice at the box. A question you start on another screen waits in the box until you send it. You don't need to tell us who you are, so please leave out names and other personal details.",
        "Railway runs Ask for us. It receives your IP address when you open the workspace and keeps it in its request logs for up to 30 days. OpenAI receives your question and writes the answer from the law we send with it. It keeps a copy for up to 30 days to check for misuse, or longer if the law or safety requires it. Both may process this data outside India.",
        "We delete our copy of your question within 30 days. We don't save your IP address with it: our server holds the address in memory for about a day after your last question, to count them.",
        "We don't know which questions are yours. To see or delete one sooner, email dpo@saralprivacy.com with roughly when you sent it and what it said. We can delete our copy; we can't delete OpenAI's."
      ]
    },
    {
      id: "recipients",
      heading: "Who else receives it",
      paras: [
        "Supabase stores the checklist record, in Mumbai, India. No email service has it yet: we haven't started sending. When we do, it will be named here first. We don't sell your data or share it for anyone's marketing.",
        "For Ask, Railway and OpenAI receive the data described under \u201cIf you use Ask\u201d."
      ]
    },
    {
      id: "retention",
      heading: "How long we keep it",
      paras: [
        "For the checklist: until it is sent, and never more than 12 months after you sign up. For Ask: our copy of your question, up to 30 days. You can ask us to delete either sooner. Railway and OpenAI keep their own records for the times given under \u201cIf you use Ask\u201d."
      ]
    },
    {
      id: "rights",
      heading: "Your rights",
      paras: ["Email dpo@saralprivacy.com to:"],
      list: [
        "withdraw your consent at any time (Section 6(4));",
        "get a summary of the personal data we hold about you (Section 11);",
        "correct or erase it (Section 12);",
        "nominate someone to act for you if you die or can't act yourself (Section 14);",
        "raise a grievance (Section 13)."
      ],
      after: [
        "We reply within 30 days. If we don't resolve your grievance, you may then complain to the Data Protection Board of India; the Act requires you to come to us first (Section 13(3))."
      ]
    },
    {
      id: "changes",
      heading: "Changes",
      paras: [
        "The version and date are at the top of this page. If we add a new kind of data, purpose or service provider, we'll email everyone on the list before the change takes effect."
      ]
    }
  ]
};

/** Every word of the notice as plain text, for the citation gate and the tests. */
export function noticeText(notice = PRIVACY) {
  const parts = [notice.heading, notice.version, notice.formNotice.lead, DPO_EMAIL, notice.formNotice.link,
    notice.askNotice.lead, notice.askNotice.link];
  for (const s of notice.sections) {
    parts.push(s.heading, ...(s.paras || []));
    if (s.table) parts.push(...s.table.head, ...s.table.rows.flat());
    parts.push(...(s.list || []), ...(s.after || []));
  }
  return parts.join("\n");
}
