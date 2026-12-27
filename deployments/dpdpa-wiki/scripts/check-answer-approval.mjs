/**
 * Release gate: only wording Dilip approved is published (specs/plain-answers, AC6).
 *
 * An answer's approval carries a fingerprint of every word and citation in it,
 * and of the status templates the page fills in by date. Change one letter and
 * the approval no longer holds. A draft builds only where the build says it is
 * a preview: VERCEL_ENV=preview or ALLOW_DRAFT_ANSWERS=1. Anything else, an
 * unset variable included, is treated as a release, and production always is.
 *
 *   node scripts/check-answer-approval.mjs
 *   node scripts/check-answer-approval.mjs --fingerprint <slug>
 */
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { STATUS } from "../src/lib/answers.js";
import { answerFiles, readAnswer } from "./build-answer-passages.mjs";

/** SHA-256 over the record, less its approval, and the status templates. */
export function fingerprint({ approved: _approved, ...record }, status = STATUS) {
  return createHash("sha256").update(JSON.stringify([record, status])).digest("hex");
}

/** null when the approval holds; else "not approved" or "changed since approval". */
export function approvalOf(record) {
  const a = record.approved;
  if (!a?.by || !/^\d{4}-\d{2}-\d{2}$/.test(a.on || "") || !a.fingerprint) return "not approved";
  return a.fingerprint === fingerprint(record) ? null : "changed since approval";
}

export function draftsAllowed(env = process.env) {
  if (env.VERCEL_ENV === "production") return false;
  return env.VERCEL_ENV === "preview" || env.ALLOW_DRAFT_ANSWERS === "1";
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  // --file is for the tests. It is an argument, not a variable, so nothing set in
  // a build's environment can point the gate at another record.
  const file = process.argv.indexOf("--file");
  const files = file > 0 ? [process.argv[file + 1]] : answerFiles();
  const records = files.map(readAnswer);
  const at = process.argv.indexOf("--fingerprint");
  if (at > 0) {
    const r = records.find((x) => x.slug === process.argv[at + 1]);
    if (!r) { console.error(`check-answer-approval: no answer "${process.argv[at + 1]}"`); process.exit(1); }
    console.log(fingerprint(r));
    process.exit(0);
  }
  const problems = records.map((r) => [r.slug, approvalOf(r)]).filter(([, p]) => p);
  if (problems.length && !draftsAllowed()) {
    for (const [slug, p] of problems) console.error(`check-answer-approval: answer ${slug}: ${p}`);
    process.exit(1);
  }
  console.log(problems.length
    ? `check-answer-approval: preview build, ${problems.length} draft answer(s) marked on the page`
    : `check-answer-approval: ok — ${records.length} answer(s) approved`);
}
