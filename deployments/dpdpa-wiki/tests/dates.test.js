/* Start dates follow the calendar in India (specs/plain-answers, AC7, E7). */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import { isInForce, indiaDay } from "../src/lib/dates.js";
import { laterOf } from "../src/lib/useToday.js";
import { commencement, getProvision } from "../src/lib/law.js";

const before = new Date("2027-05-12T18:29:00Z"); // 23:59 in India on 12 May
const after = new Date("2027-05-12T18:31:00Z"); // 00:01 in India on 13 May

describe("ac7: a Rule starts at midnight in India", () => {
  it("switches between 23:59 and 00:01", () => {
    expect(indiaDay(before)).toBe("2027-05-12");
    expect(indiaDay(after)).toBe("2027-05-13");
    expect(isInForce({ in_force_from: "2027-05-13" }, before)).toBe(false);
    expect(isInForce({ in_force_from: "2027-05-13" }, after)).toBe(true);
  });
  it("does not depend on how a browser writes dates", () => {
    const src = fs.readFileSync(new URL("../src/lib/dates.js", import.meta.url), "utf8");
    expect(src).not.toMatch(/Intl\.|toLocale/);
  });
  it("carries into the badge on a Rule's page", () => {
    expect(commencement(getProvision("R7"), before).label).toBe("Applies from 13 May 2027");
    expect(commencement(getProvision("R7"), after).label).toBe("In force since 13 May 2027");
  });
  it("says nothing without a date", () => expect(isInForce({ in_force_from: null }, after)).toBeNull());
  it("never works from a day before the page was made", () => {
    const built = new Date("2027-05-13T00:00:00Z");
    expect(laterOf(built, new Date("2020-01-01T00:00:00Z"))).toBe(built);
    expect(laterOf(built, new Date("2027-06-01T00:00:00Z")).toISOString()).toMatch(/^2027-06-01/);
  });
});
