import { describe, it, expect } from "vitest";
import { unitsOf, unitText } from "../src/lib/units.js";
import { listProvisions, getProvision } from "../src/lib/law.js";

describe("sub-section splitter (round-2 rework)", () => {
  it("numbers every section's and rule's sub-sections 1..n", () => {
    for (const p of listProvisions().filter((x) => /^(section|rule)$/.test(x.kind))) {
      const ids = unitsOf(p.text).map((u) => Number(u.id));
      expect(ids.every((x, i) => x === i + 1), `${p.label}: ${ids}`).toBe(true);
    }
  });

  it("keeps a sub-section whole and leaves its Illustration out", () => {
    const s8 = getProvision("S8").text.replace(/\s+/g, " ");
    const u7 = unitText(getProvision("S8").text, "7");
    expect(u7.startsWith("(7) A Data Fiduciary shall, unless retention")).toBe(true);
    expect(u7.endsWith("to such Data Processor.")).toBe(true);
    expect(u7).not.toContain("Illustration");
    expect(s8).toContain(u7);
  });

  it("does not start a sub-section at a mid-sentence reference", () => {
    const u4 = unitText(getProvision("S9").text, "4");
    expect(u4.startsWith("(4) The provisions of sub-sections (1) and (3) shall not be applicable")).toBe(true);
    expect(u4.endsWith("as may be prescribed.")).toBe(true);
  });

  it("reads the gazette's spaced \"( 1)\"", () => {
    expect(unitText(getProvision("S20").text, "1")).toMatch(/^\( 1\) The salary/);
  });

  it("returns null for a sub-section that does not exist", () => {
    expect(unitText(getProvision("S8").text, "99")).toBeNull();
  });
});
