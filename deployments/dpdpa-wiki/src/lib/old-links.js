/* Links to parts of the old front page, saved or shared before its business
   content moved (specs/plain-answers, AC2). Three forms, and no other. */
export function oldLinkTarget(hash) {
  return /^#(?:sit-[a-z]+(?:-[a-z]+)*|assessment|checklist)$/.test(hash) ? `/for-organisations${hash}` : null;
}
