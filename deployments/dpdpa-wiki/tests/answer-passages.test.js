/* The law behind each plain answer (specs/plain-answers, AC5, E5). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { answerFiles, readAnswer } from "../scripts/build-answer-passages.mjs";
import { passageFor, clauseText, passageKey, citesOf, citeProblems } from "../src/lib/answer-passages.js";
import { getProvision } from "../src/lib/law.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), "utf8"));
const record = read("src/data/answers/personal-data-breach.json");
const passages = read("src/data/answers/passages.json");
const law = new Map(read("src/data/law/provisions.json").provisions.map((p) => [p.label, p]));
const glossary = read("src/data/law/glossary.json");
const cites = answerFiles().map(readAnswer).flatMap(citesOf);

const plant = (name, value) => {
  const p = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "ans-")), name);
  fs.writeFileSync(p, JSON.stringify(value, null, 1) + "\n");
  return p;
};
const gate = (args = [], env = {}) => spawnSync("node", ["scripts/check-citations.mjs", ...args], { cwd: root, env: { ...process.env, ...env }, encoding: "utf8" });
const badCite = (change) => {
  const bad = structuredClone(record);
  Object.assign(bad.sections[0].blocks[0].cites[0], change);
  return gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr;
};

describe("ac5: passages come whole from the law file", () => {
  it("finds numbered sub-sections, a definition, and a provision with neither", () => {
    expect(passageFor({ provision: "S8", unit: "6" }, law, glossary).text).toMatch(/^\(6\) In the event of a personal data breach/);
    expect(passageFor({ provision: "S2", clause: "u" }, law, glossary).text).toMatch(/^\(u\) “personal data breach” means/);
    expect(passageFor({ provision: "S34" }, law, glossary).text).toBe(
      "34. All sums realised by way of penalties imposed by the Board under this Act, shall be credited to the Consolidated Fund of India.");
  });

  it("splits clauses, keeping nested ones inside", () => {
    const r71 = passageFor({ provision: "R7", unit: "1" }, law, glossary).text;
    expect(clauseText(r71, "a")).toBe("(a) a description of the breach, including its nature, extent and the timing of its occurrence;");
    expect(clauseText(r71, "e")).toMatch(/^\(e\) business contact information/);
    expect(clauseText(r71, "f")).toBeNull();
    const r72 = passageFor({ provision: "R7", unit: "2" }, law, glossary).text;
    expect(clauseText(r72, "b")).toMatch(/^\(b\) within seventy-two hours[\s\S]*\(vi\) a report/);
    expect(clauseText(r72, "a")).not.toContain("seventy-two");
    expect(clauseText(passageFor({ provision: "S27", unit: "1" }, law, glossary).text, "b")).toMatch(/^\(b\) on a complaint made by a Data Principal/);
  });

  it("shows no heading from the next chapter, and saves every cited passage", () => {
    expect(cites.length).toBeGreaterThan(20);
    for (const c of cites) {
      const text = passages[passageKey(c)];
      expect(text, passageKey(c)).toBeTruthy();
      expect(text).toContain(c.words);
      expect(text).not.toMatch(/CHAPTER/);
      // Every saved passage is a run of the law file's own words.
      expect(getProvision(c.provision).text.replace(/\s+/g, " ")).toContain(text);
    }
    expect(Object.keys(passages)).toHaveLength(new Set(cites.map(passageKey)).size);
  });

  it("stops only where the next part of the law begins, never before an Explanation or Illustration", () => {
    for (const c of cites.filter((c) => c.unit)) {
      const full = getProvision(c.provision).text.replace(/\s+/g, " ").trim();
      const text = passages[passageKey(c)];
      const rest = full.slice(full.indexOf(text) + text.length).trim();
      expect(rest === "" || rest.startsWith(`(${Number(c.unit) + 1}) `) || /^CHAPTER [IVXLC]+\b/.test(rest), `${passageKey(c)} stops before: ${rest.slice(0, 40)}`).toBe(true);
    }
    expect(passages["S17(1)"]).toContain("Explanation.—For the purposes of this clause, the expressions “default” and “financial institution”");
    expect(passages["S17(1)"]).toMatch(/Illustration\. X, an individual, takes a loan[\s\S]*assets and liabilities\.$/);
  });
});

describe("ac5: the build stops on a bad quote", () => {
  it("passes as committed", () => expect(gate().status).toBe(0));
  it("names an unknown provision", () => expect(badCite({ provision: "S99" })).toMatch(/answer personal-data-breach: S99.*unknown provision/));
  it("names an unknown unit", () => expect(badCite({ unit: "19" })).toMatch(/answer personal-data-breach: S8\(19\).*unknown unit/));
  it("names an unknown clause", () => expect(badCite({ clause: "z" })).toMatch(/answer personal-data-breach: S8\(6\)\(z\).*unknown clause/));
  it("names words that differ by one letter", () =>
    expect(badCite({ words: "the Data Fiduciary shalt give the Board" })).toMatch(/answer personal-data-breach: S8\(6\).*words not in the law/));
  it("names words that sit in another clause", () => {
    const bad = structuredClone(record);
    bad.sections[1].blocks[1].items[0].cites[0].clause = "b";
    expect(gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr).toMatch(/R7\(1\)\(b\).*words not in the law/);
  });
  it("refuses a fragment, a cut word, and a phrase the passage repeats", () => {
    for (const words of ["a", "", "hall give the Board and", "give the Boar"]) expect(badCite({ words }), words).toMatch(/words not in the law/);
    const bad = structuredClone(record);
    bad.sections[2].blocks[3].cites[0].clause = "c";
    bad.sections[2].blocks[3].cites[0].words = "on a complaint made by a Data Principal in respect of a";
    expect(gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr).toMatch(/S27\(1\)\(c\).*appear twice/);
  });
  it("refuses a phrase cut from a hyphenated word", () => {
    const bad = structuredClone(record);
    const cite = bad.sections.flatMap((s) => s.blocks).flatMap((b) => [...(b.cites || []), ...(b.items || []).flatMap((i) => i.cites || [])])
      .find((c) => c.provision === "R7" && c.unit === "2" && c.clause === "b");
    cite.words = "two hours of becoming";
    expect(gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr).toMatch(/R7\(2\)\(b\).*words not in the law/);
  });
  it("cannot be pointed at another record from the environment, and stops on a flag with no file", () => {
    const src = fs.readFileSync(path.join(root, "scripts/check-citations.mjs"), "utf8");
    expect(src).not.toMatch(/env\.CHECK_(ANSWER|PASSAGES)_FILE/);
    for (const flag of ["--answer-file", "--passages-file"]) expect(gate([flag]).status, flag).not.toBe(0);
  });
  it("refuses a blank reason for no citation", () => {
    const bad = structuredClone(record);
    Object.assign(bad.sections[0].blocks[0], { cites: [], uncited: " " });
    expect(gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr).toMatch(/no citation/);
  });
  it("refuses a paragraph that carries no law and does not say so", () => {
    const bad = structuredClone(record);
    bad.sections[0].blocks[0].cites = [];
    expect(gate(["--answer-file", plant("personal-data-breach.json", bad)]).stderr).toMatch(/no citation/);
  });
  it("names a passages file that is out of date", () => {
    const old = { ...passages, "S8(6)": passages["S8(6)"].replace(" shall give", " may give") };
    expect(gate(["--passages-file", plant("passages.json", old)]).stderr).toMatch(/passages out of date/);
  });
});

/* A phone shows only the quoted words, so a quote must carry the "not" that
   governs it: "shall apply in respect of ..." without "Nothing contained in"
   says the opposite of Section 11(2). And "shall not apply" must carry the
   "where" that limits it, or Section 17(1) reads as if it always held. */
describe("ac5: a quote keeps the words that switch the law off, and their limit", () => {
  const lost = (words, passage = words) => {
    const after = passage.slice(passage.indexOf(words) + words.length);
    if (/\bshall apply\b/.test(words) && !/^Nothing contained/.test(words)) return "the opening Nothing";
    if (/\bany provision of this Act|\b(provisions|those) of (Chapter|section|sub-section)/i.test(words) && !/shall not apply/.test(words)) return "shall not apply";
    if (/made publicly available/.test(words) && !/^not apply to/.test(words)) return "not apply to";
    if (/\bapply$/.test(words) && /^,? *(where|if|when|unless|except|to|in respect)\b/.test(after)) return "its limit";
    return null;
  };
  it("sees each kind of cut", () => {
    expect(lost("shall apply in respect of the sharing of any personal data")).toBe("the opening Nothing");
    expect(lost("The provisions of Chapter II, except sub-sections (1) and (5) of section 8")).toBe("shall not apply");
    expect(lost("the provisions of sub-section (7) of section 8 and sub-section (3) of section 12")).toBe("shall not apply");
    expect(lost("declare that any provision of this Act")).toBe("shall not apply");
    expect(lost("personal data that is made or caused to be made publicly available by")).toBe("not apply to");
    expect(lost("those of Chapter III and section 16 shall not apply", "those of Chapter III and section 16 shall not apply where— (a) the processing")).toBe("its limit");
    expect(lost("sub-section (2) of section 12 shall not apply", "sub-section (2) of section 12 shall not apply.")).toBeNull();
  });
  it("holds on every answer", () => {
    const cut = answerFiles().map(readAnswer).flatMap((r) => citesOf(r)
      .map((c) => [passageKey(c), lost(c.words, passages[passageKey(c)])])
      .filter(([, l]) => l).map(([key, l]) => `${r.slug} ${key}: lost "${l}"`));
    expect(cut).toEqual([]);
  });
});

// A phone shows only the quoted words (evals-complaints.md, M1 and M2).
describe("an exemption is quoted with the words that switch the law off", () => {
  const records = answerFiles().map(readAnswer);
  it("on every answer that quotes one of its clauses", () => {
    for (const r of records) for (const c of citesOf(r).filter((x) => x.provision === "S17" && x.clause)) {
      const said = citesOf(r).filter((x) => x.provision === "S17" && x.unit === c.unit).some((x) => /shall not apply/.test(x.words));
      expect(said, `${r.slug} S17(${c.unit})(${c.clause})`).toBe(true);
    }
  });
  it("lets a quote run from the opening words into clause (a), and no further", () => {
    const see = records.find((r) => r.slug === "see-my-data");
    const cite = (r) => citesOf(r).find((c) => c.provision === "S17" && c.unit === "2");
    expect(cite(see).words).toMatch(/^The provisions of this Act shall not apply in respect of the processing of personal data— \(a\) by such/);
    const problems = (change) => { const bad = structuredClone(see); Object.assign(cite(bad), change); return citeProblems(bad, law, glossary).join(); };
    expect(problems({})).toBe("");
    expect(problems({ clause: "b" })).toMatch(/words not in the law/);
    const claim = citesOf(see).find((c) => c.provision === "S17" && c.unit === "1" && c.clause === "a");
    const own = claim.words;
    claim.words = "apply where— (a) the processing of personal data is necessary for enforcing any legal right or claim";
    expect(citeProblems(see, law, glossary).join()).toMatch(/words not in the law/);
    claim.words = own;
    // Cut after the "not", it would say the opposite.
    expect(problems({ words: cite(see).words.replace(/^The provisions of this Act shall not /, "") })).toMatch(/words not in the law/);
    expect(problems({ words: "The provisions of this Act shall not apply in respect of the processing" })).toMatch(/words not in the law/);
    expect(problems({ words: passages["S17(2)"].slice(4, passages["S17(2)"].indexOf("(b)") + 30).trim() })).toMatch(/words not in the law/);
  });
});
