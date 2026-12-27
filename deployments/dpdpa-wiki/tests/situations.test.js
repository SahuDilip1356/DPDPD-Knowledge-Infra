import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { unitText } from "../src/lib/units.js";
import { getProvision } from "../src/lib/law.js";

const root = fileURLToPath(new URL("../", import.meta.url));
const file = path.join(root, "src/data/law/situations.json");
const doc = JSON.parse(fs.readFileSync(file, "utf8"));

const gate = (planted) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "sit-"));
  const p = path.join(dir, "situations.json");
  fs.writeFileSync(p, JSON.stringify(planted));
  try {
    execFileSync("node", ["scripts/check-citations.mjs"], {
      cwd: root, env: { ...process.env, CHECK_SITUATIONS_FILE: p }, stdio: "pipe",
    });
    return { ok: true, err: "" };
  } catch (e) {
    return { ok: false, err: String(e.stderr) };
  }
};

describe("situations.json (T2: AC3, AC5)", () => {
  it("holds the five approved situations, in order", () => {
    expect(doc.version).toBe(2);
    expect(doc.situations.map((s) => s.id)).toEqual(["breach", "withdraw", "retain", "notice", "children"]);
    expect(doc.situations.map((s) => s.label)).toEqual([
      "We had a data breach",
      "A customer withdrew consent",
      "We keep customer data for years",
      "We collect data through a form",
      "Our users include children",
    ]);
  });

  it("passes the gate as committed", () => {
    expect(gate(doc).ok).toBe(true);
  });

  it("names whole sub-sections, never its own quote (round-2 rework)", () => {
    for (const s of doc.situations) for (const l of s.lines) {
      expect(l.quote, `${s.id} ${l.provision}`).toBeUndefined();
      expect(unitText(getProvision(l.provision).text, l.unit), `${s.id} ${l.provision}(${l.unit})`).toBeTruthy();
    }
  });

  it("fails when situation-lines.json is edited by hand", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lines-"));
    const p = path.join(dir, "situation-lines.json");
    const saved = JSON.parse(fs.readFileSync(path.join(root, "src/data/law/situation-lines.json"), "utf8"));
    saved["S8(6)"] = saved["S8(6)"].replace(" shall give", " may give");
    fs.writeFileSync(p, JSON.stringify(saved, null, 1) + "\n");
    let err = "";
    try {
      execFileSync("node", ["scripts/check-citations.mjs"], { cwd: root, env: { ...process.env, CHECK_SITUATION_LINES_FILE: p }, stdio: "pipe" });
    } catch (e) { err = String(e.stderr); }
    expect(err).toMatch(/situation-lines.json is stale or edited by hand/);
  });

  it("fails on a line that carries its own quote", () => {
    const bad = structuredClone(doc);
    bad.situations[0].lines[0].quote = "A Data Fiduciary who is an educational institution.";
    expect(gate(bad).err).toMatch(/situation breach: line carries its own quote/);
  });

  it("fails on a sub-section that does not exist, naming both (E3)", () => {
    const bad = structuredClone(doc);
    bad.situations[0].lines[0].unit = "12";
    expect(gate(bad).err).toMatch(/situation breach: S8 has no sub-section \(12\)/);
  });

  it("fails on an unknown provision, naming both (E3)", () => {
    const bad = structuredClone(doc);
    bad.situations[1].lines[0].provision = "S99";
    expect(gate(bad).err).toMatch(/situation withdraw: line names unknown provision S99/);
  });

  it("fails on a Schedule, whose rows are not sub-sections", () => {
    const bad = structuredClone(doc);
    bad.situations[4].lines[0] = { provision: "SCH-FOURTH", unit: "1" };
    expect(gate(bad).err).toMatch(/situation children: SCH-FOURTH is not a section or rule/);
  });

  it("rejects a label over 40 characters and a duplicate id", () => {
    const bad = structuredClone(doc);
    bad.situations[2].label = "x".repeat(41);
    bad.situations[3].id = "breach";
    const r = gate(bad);
    expect(r.err).toMatch(/situation retain: label missing or over 40/);
    expect(r.err).toMatch(/situation breach: duplicate id/);
  });

  it("holds the questions back until Dilip approves them (round-3 F16)", () => {
    expect(typeof doc.questions_approved).toBe("boolean");
    const home = fs.readFileSync(path.join(root, "dist", "for-organisations", "index.html"), "utf8");
    for (const s of doc.situations) {
      if (doc.questions_approved) expect(home).toContain(s.question);
      else expect(home, s.id).not.toContain(s.question);
    }
  });

  it("stays under 20 KB (E15)", () => {
    expect(fs.statSync(file).size).toBeLessThan(20 * 1024);
  });
});
