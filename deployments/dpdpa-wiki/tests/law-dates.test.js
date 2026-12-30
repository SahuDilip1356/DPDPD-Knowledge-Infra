import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const law = () => JSON.parse(fs.readFileSync(path.join(root, "src/data/law/provisions.json"), "utf8"));

/** The build's own date check, on the law file with some start dates changed. */
function check(change = {}, extra) {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "law-")), "provisions.json");
  const data = law();
  for (const p of data.provisions) if (p.label in change) {
    const to = change[p.label];
    if (typeof to === "function") to(p); else p.in_force_from = to;
  }
  if (extra) data.provisions.unshift(extra);
  fs.writeFileSync(file, JSON.stringify(data));
  const r = spawnSync("node", ["scripts/check-law-dates.mjs", "--file", file], { cwd: root, encoding: "utf8" });
  return { code: r.status, said: r.stderr };
}

// evals-consent.md, E4: a wrong law date stops the build.
describe("the build's check of start dates", () => {
  it("runs before anything is built", () => {
    const { scripts } = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
    expect(scripts["check:dates"]).toBe("node scripts/check-law-dates.mjs");
    expect(scripts.build.indexOf("npm run check:dates")).toBeGreaterThan(-1);
    expect(scripts.build.indexOf("npm run check:dates")).toBeLessThan(scripts.build.indexOf("build:client"));
  });

  it("passes on the law as it stands", () => expect(check()).toEqual({ code: 0, said: "" }));

  it.each([
    ["a wrong date for a section", { S6: "2025-11-13" }, /S6/],
    ["a missing section date", { S13: null }, /S13/],
    ["a wrong date for the Act's Schedule", { "ACT-SCHEDULE": "2025-11-13" }, /ACT-SCHEDULE/],
    ["a wrong date for one part", { S6: (p) => { p.in_force_parts[0].from = "2027-05-13"; } }, /parts of S6/],
    ["a part left out", { S27: (p) => { delete p.in_force_parts; } }, /parts of S27/],
    ["an invented part", { S8: (p) => { p.in_force_parts = [{ name: "Section 8(1)", units: ["1"], from: "2025-11-13" }]; } }, /parts of S8/],
    ["a part under the wrong name", { S6: (p) => { p.in_force_parts[0].name = "Section 6(8)"; } }, /parts of S6/],
    ["a part numbered in a way no page can match", { S6: (p) => { p.in_force_parts[0].units = [9]; } }, /parts of S6/],
    ["a section in parts shown as one", { S44: (p) => { delete p.in_force_by_part; } }, /parts of S44/],
    ["two Rules moved together", { R8: "2027-06-01", R14: "2027-06-01" }, /R8[\s\S]*R14/],
    ["a Rule and its Schedule moved together", { R4: "2026-11-14", "SCH-FIRST": "2026-11-14" }, /R4[\s\S]*SCH-FIRST/],
    ["a missing Rule date", { R7: null }, /R7/]
  ])("stops the build on %s", (_, change, names) => {
    const { code, said } = check(change);
    expect(code).toBe(1);
    expect(said).toMatch(names);
  });

  it("stops the build on a section listed twice", () => {
    const { code, said } = check({}, { ...law().provisions.find((p) => p.label === "S13"), in_force_from: "2025-11-13" });
    expect(code).toBe(1);
    expect(said).toMatch(/S13.*twice/);
  });

  it("stops the build on a provision with no date field at all", () => {
    expect(check({ S6: undefined }).code).toBe(1);
  });
});
