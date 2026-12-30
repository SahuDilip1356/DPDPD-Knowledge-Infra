/* The front page's search (specs/plain-answers, AC8, AC9; E8, E9). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { find, clip } from "../src/lib/search.js";
import words from "../src/data/search-words.json";
import { listProvisions, listGlossary, routeFor } from "../src/lib/law.js";
import topics from "../src/data/search-topics.json";
import { ANSWERS } from "../src/data/answers/index.js";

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
    ["delete my data", "/questions/delete-my-data"],
    ["withdraw consent", "/questions/take-back-consent"],
    ["child data", "/act/section-9"],
    ["is this law applicable now", "/#when"],
    ["rule 7", "/rules/rule-7"],
    ["sec. 33", "/act/section-33"],
    ["consent manager", "/glossary/consent-manager"],
    // The front page's own questions, typed as they are written.
    ["What happens if my personal data is breached?", "/questions/personal-data-breach"],
    ["Can I ask a company to delete my data?", "/questions/delete-my-data"],
    ["Can I take back my consent?", "/questions/take-back-consent"],
    ["What can I ask a company about my data?", "/questions/see-my-data"],
    ["What protects a child’s data?", "/act/section-9"],
    ["Where do I complain?", "/questions/complain"],
    ["Where do I complain about how a company handles my data?", "/questions/complain"],
    // What the first-time reader typed.
    ["bank ne data leak kiya paisa milega kya", "/questions/personal-data-breach"],
    ["mera data delete karo", "/questions/delete-my-data"],
    ["delete my account", "/questions/delete-my-data"],
    ["erase my data", "/questions/delete-my-data"],
    ["remove my number", "/questions/delete-my-data"],
    ["photo hatao", "/questions/delete-my-data"],
    ["section 12", "/act/section-12"],
    // Everyday nouns must not pull a leak, a correction or a child's photo to the deletion answer.
    ["my bank account number got leaked", "/questions/personal-data-breach"],
    ["account number stolen", "/questions/personal-data-breach"],
    ["bank account number hacked", "/questions/personal-data-breach"],
    ["account number leaked", "/questions/personal-data-breach"],
    ["correct my number", "/act/section-12"],
    ["children's photos", "/act/section-9"],
    ["removal of chairperson", "/act/section-19"],
    // "account", "phone number" and "company" say nothing about what the reader wants; the other word decides.
    ["my account was breached", "/questions/personal-data-breach"],
    ["my account was hacked", "/questions/personal-data-breach"],
    ["account details leaked", "/questions/personal-data-breach"],
    ["copy of my account data", "/questions/see-my-data"],
    ["account data without consent", "/act/section-6"],
    ["complain about my account", "/questions/complain"],
    ["child's account", "/act/section-9"],
    ["correct my account details", "/act/section-12"],
    ["remove consent", "/questions/take-back-consent"],
    ["delete my phone number", "/questions/delete-my-data"],
    ["phone number hatao", "/questions/delete-my-data"],
    ["my phone number got leaked", "/questions/personal-data-breach"],
    ["copy of my phone number", "/questions/see-my-data"],
    ["complain about my company", "/questions/complain"],
    ["phone number", "/act/section-5"],
    ["someone sold my phone number", "/act/section-5"],
    ["shop wants my phone number", "/act/section-5"],
    ["close my account", "/questions/delete-my-data"],
    ["deactivate my account", "/questions/delete-my-data"],
    ["account band karo", "/questions/delete-my-data"],
    ["account hatao", "/questions/delete-my-data"],
    ["company won't delete my data", "/questions/delete-my-data"],
    ["erase my child's data", "/questions/delete-my-data"],
    // The public's words must not lead to the organisations page.
    ["app is using my data without consent", "/act/section-6"],
    ["small shop", "/for-organisations"],
    ["dukaan", "/for-organisations"],
    // Seeing your data (evals-see.md, E6).
    ["Can I see the data a company has about me?", "/questions/see-my-data"],
    ["see my data", "/questions/see-my-data"],
    ["show me my data", "/questions/see-my-data"],
    ["who did they share my data with", "/questions/see-my-data"],
    ["copy of my data", "/questions/see-my-data"],
    ["access my data", "/questions/see-my-data"],
    ["data dikhao", "/questions/see-my-data"],
    ["section 11", "/act/section-11"],
    ["copy of my photos", "/act/section-11"],
    ["shop took a copy of my aadhaar", "/act/section-5"],
    ["access without permission", "/act/section-6"],
    ["see my child's data", "/act/section-9"],
    ["show penalty", "/act/section-33"],
    ["complain about access", "/questions/complain"],
    ["revoke access", "/questions/take-back-consent"],
    ["stop sharing my data", "/questions/take-back-consent"],
    ["ask a company to delete my data", "/questions/delete-my-data"],
    ["how do I see if my data was leaked", "/questions/personal-data-breach"],
    // Taking back consent (evals-consent.md, E6).
    ["can i get my money back", "/questions/personal-data-breach"],
    ["paisa wapas", "/questions/personal-data-breach"],
    ["lost my data how to get it back", "/questions/personal-data-breach"],
    ["compensation if they do not stop", "/questions/personal-data-breach"],
    ["company lost my data can i cancel my account", "/questions/personal-data-breach"],
    ["cancel order refund", "/questions/personal-data-breach"],
    ["section 12 complaint", "/act/section-12"],
    ["rule 7 delete", "/rules/rule-7"],
    ["right to withdraw", "/questions/take-back-consent"],
    ["do i have the right to withdraw", "/questions/take-back-consent"],
    ["do i have the right to stop using my data", "/questions/take-back-consent"],
    ["right to stop emails", "/questions/take-back-consent"],
    ["right to cancel my account", "/questions/delete-my-data"],
    ["right to stop after a breach", "/questions/personal-data-breach"],
    ["unsubscribe me and note my complaint", "/questions/complain"],
    ["personal data breach", "/questions/personal-data-breach"],
    ["close my account and stop emails", "/questions/delete-my-data"],
    ["get my closed account back", "/questions/delete-my-data"],
    ["closed my account but they did not stop emails", "/questions/delete-my-data"],
    ["close my account and revoke access", "/questions/delete-my-data"],
    ["close my account and cancel my card", "/questions/delete-my-data"],
    ["stop closing my account", "/questions/delete-my-data"],
    ["company did not stop breach", "/questions/personal-data-breach"],
    ["cancel my account after a breach", "/questions/personal-data-breach"],
    ["delete my data and stop calling me", "/questions/delete-my-data"],
    ["delete my account and unsubscribe me", "/questions/delete-my-data"],
    ["complaint withdrawal", "/questions/complain"],
    ["I have withdrawn my consent", "/questions/take-back-consent"],
    ["consent revoked", "/questions/take-back-consent"],
    ["can a company take my data", "/questions/see-my-data"],
    ["closing my complaint", "/questions/complain"],
    ["withdraw my consent", "/questions/take-back-consent"],
    ["take back consent", "/questions/take-back-consent"],
    ["revoke consent", "/questions/take-back-consent"],
    ["cancel my consent", "/questions/take-back-consent"],
    ["consent wapas", "/questions/take-back-consent"],
    ["unsubscribe", "/questions/take-back-consent"],
    ["stop using my data", "/questions/take-back-consent"],
    ["consent", "/act/section-6"],
    ["cancel my account", "/questions/delete-my-data"],
    ["withdraw complaint", "/questions/complain"],
    ["take a complaint to the board", "/questions/complain"],
    // A plain answer needs one of its own words: its title also holds "ask" and "company".
    ["what data does the company have", "/questions/see-my-data"],
    ["what does the company know about me", "/questions/see-my-data"],
    ["which company has my data", "/questions/see-my-data"],
    ["company", "/questions/see-my-data"],
    ["who can I ask", "/questions/see-my-data"],
    ["company sold my number", "/act/section-5"],
    ["account closed but data kept", "/questions/delete-my-data"],
    ["close the complaint", "/questions/complain"],
    ["breached", "/questions/personal-data-breach"]
  ])("%s", (typed, to) => expect(top(typed)?.to).toBe(to));

  // Dilip's rule, 28 December 2026: an answer's title alone never brings it up. Holds for every answer added later.
  it.each(ANSWERS.map((a) => [a.slug, a.question]))("own words only: %s", (slug, question) => {
    const own = words[slug].split(" ");
    const others = question.toLowerCase().split(/[^a-z]+/).filter((w) => w && !own.some((o) => o === w || (w.length > 3 && o.startsWith(w))));
    expect(others.length).toBeGreaterThan(3);
    for (const t of [...others, others.join(" ")]) expect(find(t, today).map((x) => x.to), t).not.toContain(`/questions/${slug}`);
    expect(top(question).to).toBe(`/questions/${slug}`);
  });

  // Dilip's choice, 28 December 2026: subjects are asked in a fixed order and the first that fits wins.
  describe("the fixed order", () => {
    const say = (t) => t.any.split(" ").flatMap((w) => (t.with ? t.with.split(" ").map((x) => `${w} ${x}`) : [w]));
    // An answer with a "-with" list comes after all of these; its own tests are below.
    const last = (a) => `${a.slug}-with` in words;
    it("puts each subject's page first for each of its words, whatever else is typed with it", () => {
      for (const t of topics) for (const w of say(t)) for (const s of ["", " my account", " my right to", " the company", " my child photo", " penalty notice"]) expect(top(w + s)?.to, w + s).toBe(t.to);
    });
    it("lets the earlier subject win for every pair of words, in either order", () => {
      topics.forEach((a, i) => topics.slice(i + 1).forEach((b) => {
        for (const x of say(a)) for (const y of say(b)) {
          // "consent" with an action word is a subject of its own, asked before the action words.
          const first = topics.find((t) => say(t).some((w) => w.split(" ").every((p) => `${x} ${y}`.split(" ").includes(p))));
          for (const t of [`${x} ${y}`, `${y} my ${x}`]) expect(top(t)?.to, t).toBe(first.to);
        }
      }));
    });
    it("gives every word an answer owns a place in the order", () => {
      // Too general to decide alone: they give way to any subject typed with them.
      const general = new Set("data notice tell told 72 hours seventy-two".split(" "));
      for (const a of ANSWERS.filter((x) => !last(x))) {
        const placed = topics.filter((t) => t.to === `/questions/${a.slug}`).flatMap((t) => `${t.any} ${t.with || ""}`.split(" "));
        expect(words[a.slug].split(" ").filter((w) => !placed.includes(w) && !general.has(w)), a.slug).toEqual([]);
      }
    });
    it("uses only words the answer owns, and pages that exist", () => {
      for (const t of topics) {
        const slug = t.to.startsWith("/questions/") && t.to.split("/").pop();
        if (slug) for (const w of (t.with || t.any).split(" ")) expect(words[slug].split(" "), `${slug}: ${w}`).toContain(w);
      }
      expect(new Set(topics.map((t) => t.to))).toEqual(new Set([...ANSWERS.filter((a) => !last(a)).map((a) => `/questions/${a.slug}`)]));
    });
  });

  it("opens a page whose full title is typed, whatever subject its words suggest", () => {
    // "Definitions" and other one-word titles stay open to better matches.
    for (const p of listProvisions().filter((x) => x.title.includes(" "))) {
      const same = listProvisions().filter((x) => x.title === p.title).map(routeFor);
      expect(same, p.title).toContain(top(p.title)?.to);
    }
    for (const q of ["Power to remove difficulties", "intimation of personal data breach."]) expect(top(q).to, q).toMatch(/section-43|rule-7/);
  });

  // Words such as "stop" and "cancel" go with many subjects: the subject decides.
  it.each([
    ["breach", "/questions/personal-data-breach"], ["breached", "/questions/personal-data-breach"], ["leak", "/questions/personal-data-breach"],
    ["leaked", "/questions/personal-data-breach"], ["hacked", "/questions/personal-data-breach"], ["stolen", "/questions/personal-data-breach"],
    ["delete", "/questions/delete-my-data"], ["erase", "/questions/delete-my-data"], ["deletion", "/questions/delete-my-data"],
    ["complaint", "/questions/complain"], ["grievance", "/questions/complain"], ["shikayat", "/questions/complain"],
    ["consent", "/questions/take-back-consent"]
  ])("the subject decides: %s", (subject, to) => {
    for (const verb of ["stop", "cancel", "remove", "withdraw", "revoke", "withdrawal", "wapas", "take back"]) {
      for (const t of [`${verb} ${subject}`, `${verb} my ${subject} please`, `${subject} ${verb}`]) expect(top(t)?.to, t).toBe(to);
    }
  });

  // Two action words together say nothing about a complaint until one is mentioned.
  it("complaints need a complaint word", () => {
    const actions = ["stop", "back", "cancel", "remove", "withdraw", "revoke", "wapas", "close", "closed", "closing"];
    for (const a of actions) for (const b of actions) {
      expect(top(`${a} ${b} account`)?.to, `${a} ${b}`).not.toBe("/questions/complain");
      expect(top(`${a} ${b} complaint`)?.to, `${a} ${b} complaint`).toBe("/questions/complain");
    }
  });

  // Whatever thing is named, the intent decides: 14 things in 14 kinds of question.
  it.each([
    ["my X was breached", "/questions/personal-data-breach"], ["my X got leaked", "/questions/personal-data-breach"],
    ["X hacked", "/questions/personal-data-breach"], ["X stolen", "/questions/personal-data-breach"],
    ["X used without consent", "/act/section-6"], ["withdraw consent for my X", "/questions/take-back-consent"],
    ["complain about my X", "/questions/complain"], ["my child's X", "/act/section-9"],
    ["delete my X", "/questions/delete-my-data"], ["erase my X", "/questions/delete-my-data"], ["remove my X", "/questions/delete-my-data"],
    ["X delete karo", "/questions/delete-my-data"], ["X hatao", "/questions/delete-my-data"]
  ])("any thing: %s", (t, to) => {
    for (const x of ["account", "bank account", "number", "phone number", "photo", "photos", "email", "profile", "aadhaar", "records", "details", "messages", "app", "company"]) {
      expect(top(t.replace("X", x))?.to, t.replace("X", x)).toBe(to);
    }
  });

  // Seeing your data comes last: it shows only when nothing but its own words was typed (evals-see.md, E7).
  describe("seeing your data gives way to every other subject", () => {
    const seen = (t) => find(t, today).some((r) => r.to === "/questions/see-my-data");
    const mine = words["see-my-data"].split(" ");
    it("shows for each of its words with nothing else", () => {
      for (const w of mine.filter((x) => !["who", "did", "they", "which"].includes(x))) for (const t of [w, `${w} my data`]) expect(top(t)?.to, t).toBe("/questions/see-my-data");
      for (const x of ["account", "number", "phone number"]) expect(top(`copy of my ${x}`)?.to, x).toBe("/questions/see-my-data");
    });
    // Written out, not read from the list, so a word dropped from it or added to it fails here.
    it.each(["see my data", "seeing my data", "view my data", "show my data", "access my data", "copy of my data", "copies of my data", "summary of my data", "what do they know about me", "who knows my data", "do they hold my data", "who holds my data", "company holding my data", "did they share my data", "who shared my data", "data sharing", "mera data dekhna hai", "mera data dekho", "data dikhao", "see my personal data", "see my account", "copy of my phone number"])("shows for: %s", (t) => expect(top(t)?.to).toBe("/questions/see-my-data"));
    it.each(["show my data to the police", "bank wants to see my data", "see my medical data", "can my boss see my data", "copy of my passport", "who can see my photos", "know the penalty for sharing data"])("stays away for: %s", (t) => expect(seen(t)).toBe(false));
    it("is not listed at all once another subject, or the law itself, is named", () => {
      const others = ["penalty", "child", "school", "breach", "consent", "notice", "board", "order", "business", "shop", "aadhaar", "photo", "employer", "hospital", "bank", "complaint", "marketing", "camera", "delete", "stop", "act", "law", "rule", "rules", "section"];
      for (const w of mine) for (const o of others) for (const t of [`${w} ${o}`, `${o} ${w} my data`]) expect(seen(t), t).toBe(false);
      for (const t of ["copy of the act", "show law", "know the rules", "डेटा copy"]) expect(seen(t), t).toBe(false);
    });
  });

  // The organisations page is for a search made up wholly of business words.
  it.each([
    "how do I check my data", "my data was found online", "can a business share my data", "check what data a company has on me",
    "shop took my photo", "can my employer read my messages", "website took my data", "app is using my data without consent",
    "what can a shop do with my data", "can a business have my personal data", "my employer", "what can an app do", "website",
    "small finance app sent my photos to contacts", "startup sold my number", "shopkeeper asked for aadhaar", "dukaan wale ne number liya",
    "is my company allowed to track me", "who runs this website", "business is calling me again and again", "developer leaked my data",
    "I was assessed by a bank", "founded", "shopping site has my card", "law", "act", "company", "found", "check",
    // Hindi and English mixed: the Hindi words count too.
    "shop ने मेरा नंबर ले लिया", "business वाले बार बार फ़ोन करते हैं", "startup ने मेरा नंबर बेच दिया", "owner ने मेरा आधार माँगा", "मेरा shop", "দোকান shop",
    "who is the owner of this app", "who is the developer of this website", "who can run this app"
  ])("public: %s", (t) => expect(find(t, today).map((r) => r.to)).not.toContain("/for-organisations"));

  it.each([
    "small shop", "dukaan", "shops", "startup founder", "i am a founder", "what must my business do", "i run a small company",
    "website owner", "app developer", "dpdpa for small business", "what does the law say for my shop", "compliance checklist",
    "assessment", "what must organisations do", "business owner",
    "i'm a founder", "I’m a shop owner", "my shop's website", "SMALL SHOP!", "2 shops"
  ])("business: %s", (t) => expect(top(t)?.to).toBe("/for-organisations"));

  it("says what each result is, with its date line, and shows at most six", () => {
    expect(top("my data was leaked")).toMatchObject({ kind: "Plain answer", note: "Rule 7 applies from 13 May 2027" });
    expect(top("section 6")).toMatchObject({ title: "Section 6: Consent", kind: "The Act", note: "Applies from 13 May 2027. Section 6(9) has applied since 13 November 2026." });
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
