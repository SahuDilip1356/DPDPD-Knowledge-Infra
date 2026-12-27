/**
 * Ask with the back end off, and the privacy note beside its box.
 */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { ROOT } from "./helpers/dist.js";
import { offlineReply } from "../src/components/screens/AskIntelligence.jsx";
import { PRIVACY, noticeText } from "../src/data/privacyNotice.js";

describe("with the back end off, a sample is never shown as a real answer", () => {
  for (const q of ["What must a notice say?", "What is the penalty?", "Can I cook rice?"]) {
    it(`"${q}" gets a reply marked as a sample, not as grounded`, () => {
      const reply = offlineReply(q);
      expect(reply.sample).toBe(true);
      expect(reply.grounded).toBe(false);
      expect(reply.qualifications).toMatch(/offline/i);
      expect(reply.qualifications).not.toMatch(/grounded/i);
    });
  }
  it("a question no sample covers is not reported as a search that found nothing", () => {
    expect(offlineReply("Can I cook rice?").text).not.toMatch(/INSUFFICIENT_EVIDENCE|No Knowledge Objects/);
  });
});

describe("the notice covers Ask", () => {
  it("names what is kept, who receives it, for how long, and how to delete it", () => {
    const ask = PRIVACY.sections.find((s) => s.id === "ask");
    const text = JSON.stringify(ask);
    for (const s of ["question", "IP address", "Railway", "OpenAI", "outside India", "30 days", "consent"]) {
      expect(text, s).toContain(s);
    }
  });
  it("puts a short note beside the box, linked to the full notice", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/components/screens/AskIntelligence.jsx"), "utf8");
    expect(src).toContain("PRIVACY.askNotice.lead");
    expect(src).toContain("PRIVACY_PATH");
    expect(noticeText()).toContain(PRIVACY.askNotice.lead);
  });
});
