import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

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
    expect(doc.version).toBe(1);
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

  it("fails on a quote that is not in its provision, naming both (E3)", () => {
    const bad = structuredClone(doc);
    bad.situations[0].lines[0].quote = "A Data Fiduciary shall notify the Board within 72 hours.";
    const r = gate(bad);
    expect(r.ok).toBe(false);
    expect(r.err).toMatch(/situation breach: quote is not in S8/);
  });

  it("fails on an unknown provision, naming both (E3)", () => {
    const bad = structuredClone(doc);
    bad.situations[1].lines[0].provision = "S99";
    const r = gate(bad);
    expect(r.ok).toBe(false);
    expect(r.err).toMatch(/situation withdraw: line names unknown provision S99/);
  });

  it("accepts a quote whose whitespace differs from the gazette's", () => {
    const ok = structuredClone(doc);
    ok.situations[0].lines[0].quote = ok.situations[0].lines[0].quote.replace(/ /g, "  ");
    expect(gate(ok).ok).toBe(true);
  });

  it("rejects a label over 40 characters and a duplicate id", () => {
    const bad = structuredClone(doc);
    bad.situations[2].label = "x".repeat(41);
    bad.situations[3].id = "breach";
    const r = gate(bad);
    expect(r.err).toMatch(/situation retain: label missing or over 40/);
    expect(r.err).toMatch(/situation breach: duplicate id/);
  });

  it("stays under 20 KB (E15)", () => {
    expect(fs.statSync(file).size).toBeLessThan(20 * 1024);
  });
});
