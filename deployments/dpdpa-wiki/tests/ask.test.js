/**
 * Ask with the back end off, and the privacy note beside its box.
 */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { ROOT } from "./helpers/dist.js";
import React from "react";
import { renderToString } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import AskIntelligence, { offlineReply, failureReply } from "../src/components/screens/AskIntelligence.jsx";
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

describe("a question passed in from another screen waits for the reader to send it", () => {
  const box = (entry) => {
    const html = renderToString(
      React.createElement(MemoryRouter, { initialEntries: [entry] }, React.createElement(AskIntelligence))
    );
    return { value: html.match(/<input type="text"[^>]*value="([^"]*)"/)[1], html };
  };
  it("fills the box, with the note beside it, and sends nothing", () => {
    for (const entry of [
      { pathname: "/workspace/ask", state: { question: "What is a notice?" } },
      "/workspace/ask?q=What%20is%20a%20notice%3F"
    ]) {
      const { value, html } = box(entry);
      expect(value).toBe("What is a notice?");
      expect(html).toContain("Please leave out names");
      expect(html).not.toContain("Retrieving statutory evidence");
    }
  });
  it("only the form can send", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/components/screens/AskIntelligence.jsx"), "utf8");
    expect(src.match(/handleSend\b/g)).toHaveLength(2); // its definition and the form's onSubmit
    expect(src).toContain("onSubmit={handleSend}");
  });
  it("our own screens don't put the question in the address, where the host would log it", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/components/screens/CommandCenter.jsx"), "utf8");
    expect(src).not.toContain("ask?q=");
  });
});

describe("a failed question says what went wrong", () => {
  it("does not blame the site for the reader's own limit or a long question", () => {
    expect(failureReply(429).text).toMatch(/limit/i);
    expect(failureReply(422).text).toMatch(/too long/i);
    expect(failureReply(413).text).toMatch(/too long/i);
    for (const s of [413, 422, 429]) expect(failureReply(s).qualifications).not.toMatch(/fault on our side/i);
  });
  it("owns every other failure", () => {
    for (const s of [500, 503, undefined]) expect(failureReply(s).qualifications).toMatch(/fault on our side/i);
  });
});

describe("the notice covers Ask", () => {
  it("says what Railway and OpenAI keep, not only what we keep", () => {
    const text = PRIVACY.sections.find((s) => s.id === "ask").paras.join(" ");
    expect(text).toMatch(/Railway runs Ask[^.]*\.[^.]*request logs for up to 30 days/);
    expect(text).toMatch(/OpenAI receives[^.]*\. It keeps a copy for up to 30 days[^.]*longer/);
    expect(text).not.toMatch(/cleared when the server restarts/);
    expect(PRIVACY.askNotice.lead).toMatch(/OpenAI[^.]*keep/);
  });
  it("names what is kept, who receives it, for how long, and how to delete it", () => {
    const ask = PRIVACY.sections.find((s) => s.id === "ask");
    const text = JSON.stringify(ask);
    for (const s of ["question", "IP address", "Railway", "OpenAI", "outside India", "30 days", "consent"]) {
      expect(text, s).toContain(s);
    }
  });
  it("names Railway and OpenAI where the notice lists who receives data", () => {
    const text = PRIVACY.sections.find((s) => s.id === "recipients").paras.join(" ");
    expect(text).toContain("For Ask, Railway and OpenAI receive the data described under \u201cIf you use Ask\u201d.");
  });
  it("puts a short note beside the box, linked to the full notice", () => {
    const src = fs.readFileSync(path.join(ROOT, "src/components/screens/AskIntelligence.jsx"), "utf8");
    expect(src).toContain("PRIVACY.askNotice.lead");
    expect(src).toContain("PRIVACY_PATH");
    expect(noticeText()).toContain(PRIVACY.askNotice.lead);
  });
});
