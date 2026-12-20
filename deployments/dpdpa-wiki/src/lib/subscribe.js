import { NOTICE_VERSION } from "../data/privacyNotice.js";

/**
 * The row a checklist sign-up writes to public.subscribers.
 *
 * It records the version of the privacy notice the person saw, so the consent
 * can be shown later (Section 6(10)). Nothing else about the person is sent.
 */
export function subscriberRecord({ email, intent, sourcePath, score = null }) {
  return {
    email: String(email).trim(),
    intent,
    source_path: sourcePath,
    assessment_score: score,
    metadata: { notice_version: NOTICE_VERSION }
  };
}
