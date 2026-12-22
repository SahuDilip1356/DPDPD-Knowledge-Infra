import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { buildIndex } from "../scripts/build-reader-index.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const { provisions } = JSON.parse(fs.readFileSync(path.join(root, "src/data/law/provisions.json"), "utf8"));
const indexPath = path.join(root, "src/data/law/reader-index.json");

describe("reader-index.json (T1: AC7, AC8)", () => {
  it("exists, is current and records its source", () => {
    const idx = JSON.parse(fs.readFileSync(indexPath, "utf8"));
    expect(idx.version).toBe(1);
    expect(idx.built_from.answers).toBe(511);
    expect(idx.built_from.answers_sha256).toMatch(/^[0-9a-f]{64}$/);
    execFileSync("node", ["scripts/build-reader-index.mjs", "--check"], { cwd: root });
  });

  it("gives Section 8 its answer count and top read-with, and no unreviewed question (E7, E8)", () => {
    const s8 = JSON.parse(fs.readFileSync(indexPath, "utf8")).provisions.S8;
    expect(s8.answer_count).toBe(106);
    // reviewed-questions.json is empty until the legal gate clears titles.
    expect(s8.questions).toEqual([]);
    expect(s8.read_with).toEqual([
      { provision: "R7", count: 17 },
      { provision: "R13", count: 14 },
      { provision: "R6", count: 11 },
    ]);
  });

  it("keeps every label known, every count at least two and every list capped", () => {
    const idx = JSON.parse(fs.readFileSync(indexPath, "utf8")).provisions;
    const labels = new Set(provisions.map((p) => p.label));
    for (const [label, e] of Object.entries(idx)) {
      expect(labels.has(label), label).toBe(true);
      expect(e.questions.length).toBeLessThanOrEqual(5);
      expect(e.read_with.length).toBeLessThanOrEqual(3);
      for (const r of e.read_with) {
        expect(labels.has(r.provision), r.provision).toBe(true);
        expect(r.provision).not.toBe(label);
        expect(r.count).toBeGreaterThanOrEqual(2);
      }
    }
  });

  it("carries no answer summaries, only titles", () => {
    const raw = fs.readFileSync(indexPath, "utf8");
    expect(raw).not.toMatch(/"summary"|"evidence"|"business_impact"/);
  });

  it("drops a pair cited together only once and skips unknown labels", () => {
    const answers = [
      { title: "A?", body: { cited: ["S5", "R3"] } },
      { title: "B?", body: { cited: ["S5", "R3", "S6"] } },
      { title: "C?", body: { cited: ["S5", "X99"] } },
    ];
    const { provisions: out, unknown } = buildIndex(answers, provisions);
    expect(out.S5.answer_count).toBe(3);
    expect(out.S5.read_with).toEqual([{ provision: "R3", count: 2 }]);
    expect(out.S5.questions).toEqual(["C?", "A?", "B?"]);
    expect(unknown).toEqual(["X99"]);
    expect(out.S9).toBeUndefined();
  });

  it("--check fails on a stale file", () => {
    const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "ri-")), "reader-index.json");
    fs.writeFileSync(tmp, "{}\n");
    expect(() => execFileSync("node", ["scripts/build-reader-index.mjs", "--check"], {
      cwd: root, env: { ...process.env, READER_INDEX_OUT: tmp }, stdio: "pipe",
    })).toThrow();
  });
});
