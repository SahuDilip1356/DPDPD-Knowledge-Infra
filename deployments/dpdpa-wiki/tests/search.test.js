/* The front page's search (specs/plain-answers, AC8, AC9; E8, E9). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { find, clip } from "../src/lib/search.js";

const today = new Date("2026-12-27T06:00:00Z");
const top = (typed) => find(typed, today)[0];

describe("ac8: everyday searches reach the right place", () => {
  it.each([
    ["my data was leaked", "/questions/personal-data-breach"],
    ["my bank says my data leaked", "/questions/personal-data-breach"],
    ["mera data leak ho gaya", "/questions/personal-data-breach"],
    ["will I get compensation", "/questions/personal-data-breach"],
    ["72 hours", "/questions/personal-data-breach"],
    ["section 6", "/act/section-6"],
    ["delete my data", "/act/section-12"],
    ["withdraw consent", "/act/section-6"],
    ["child data", "/act/section-9"],
    ["is this law applicable now", "/#when"],
    ["rule 7", "/rules/rule-7"],
    ["sec. 33", "/act/section-33"],
    ["consent manager", "/glossary/consent-manager"],
    // The front page's own questions, typed as they are written.
    ["What happens if my personal data is breached?", "/questions/personal-data-breach"],
    ["Can I ask a company to delete my data?", "/act/section-12"],
    ["Can I take back my consent?", "/act/section-6"],
    ["What can I ask a company about my data?", "/act/section-11"],
    ["What protects a child’s data?", "/act/section-9"],
    ["Where do I complain?", "/act/section-13"],
    // What the first-time reader typed.
    ["bank ne data leak kiya paisa milega kya", "/questions/personal-data-breach"],
    ["mera data delete karo", "/act/section-12"],
    // The public's words must not lead to the organisations page.
    ["app is using my data without consent", "/act/section-6"],
    ["small shop", "/for-organisations"],
    ["dukaan", "/for-organisations"]
  ])("%s", (typed, to) => expect(top(typed)?.to).toBe(to));

  it("keeps an employee's or app user's question off the organisations page", () => {
    for (const t of ["can my employer read my messages", "website took my data", "app is using my data without consent"]) {
      expect(find(t, today).map((r) => r.to), t).not.toContain("/for-organisations");
    }
  });

  it("says what each result is, with its date line, and shows at most six", () => {
    expect(top("my data was leaked")).toMatchObject({ kind: "Plain answer", note: "Rule 7 applies from 13 May 2027" });
    expect(top("section 6")).toMatchObject({ title: "Section 6: Consent", kind: "The Act", note: "Start date still being checked" });
    expect(top("rule 4")).toMatchObject({ kind: "The Rules", note: "In force since 13 November 2026" });
    expect(top("consent manager").kind).toBe("Definition");
    for (const t of ["data", "consent", "board"]) expect(find(t, today).length).toBeLessThanOrEqual(6);
  });
});

describe("ac9: search is safe and private", () => {
  it("finds nothing for nothing, noise, or another script", () => {
    for (const t of ["", "   ", "the of and", "zzqx", "मेरा डेटा", "(((", "\\"]) expect(find(t, today)).toEqual([]);
  });
  it("answers a 5,000-character search within 100 ms", () => {
    const long = "breach consent (a+)+$ child notice ".repeat(150).slice(0, 5000);
    find("warm up", today);
    const t0 = performance.now();
    find(long, today);
    expect(performance.now() - t0).toBeLessThan(100);
  });
  it("does not echo a whole essay back", () => {
    expect(clip("x".repeat(5000)).length).toBeLessThanOrEqual(81);
    expect(clip("  my   data ")).toBe("my data");
  });
  it("sends, stores and logs nothing, and leaves the field unnamed", () => {
    const src = ["../src/components/home/Search.jsx", "../src/lib/search.js"].map((f) => fs.readFileSync(new URL(f, import.meta.url), "utf8")).join("\n");
    expect(src).not.toMatch(/fetch\(|sendBeacon|XMLHttpRequest|localStorage|sessionStorage|document\.cookie|supabase|console\.|pushState|replaceState|navigate\(|dangerouslySetInnerHTML|new RegExp/);
    expect(/<input[\s\S]*?\/>/.exec(src)[0]).not.toMatch(/\sname=/);
  });
});
