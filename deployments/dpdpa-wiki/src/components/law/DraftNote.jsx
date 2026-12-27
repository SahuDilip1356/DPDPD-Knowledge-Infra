import React from "react";

/* Shown wherever a preview build carries an answer's unapproved wording
   (specs/plain-answers, AC6). A release never builds with one. */
export default function DraftNote() {
  return <p className="question-draft"><strong>Draft wording.</strong> Not yet approved, and not published.</p>;
}
