import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const law = () => JSON.parse(fs.readFileSync(path.join(root, "src/data/law/provisions.json"), "utf8"));

/** The build's own date check, on the law file with some start dates changed. */
function check(change = {}) {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "law-")), "provisions.json");
  const data = law();
  for (const p of data.provisions) if (p.label in change) p.in_force_from = change[p.label];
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
    ["an invented date for a section", { S6: "2025-11-13" }, /S6/],
    ["an invented date for the Act's Schedule", { "ACT-SCHEDULE": "2027-05-13" }, /ACT-SCHEDULE/],
    ["two Rules moved together", { R8: "2027-06-01", R14: "2027-06-01" }, /R8[\s\S]*R14/],
    ["a Rule and its Schedule moved together", { R4: "2026-11-14", "SCH-FIRST": "2026-11-14" }, /R4[\s\S]*SCH-FIRST/],
    ["a missing Rule date", { R7: null }, /R7/]
  ])("stops the build on %s", (_, change, names) => {
    const { code, said } = check(change);
    expect(code).toBe(1);
    expect(said).toMatch(names);
  });

  it("stops the build on a provision with no date field at all", () => {
    expect(check({ S6: undefined }).code).toBe(1);
  });
});
