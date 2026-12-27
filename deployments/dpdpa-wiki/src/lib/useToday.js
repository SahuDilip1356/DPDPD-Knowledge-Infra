import { useEffect, useState } from "react";

const BUILD_DAY = new Date(`${__BUILD_DAY__}T00:00:00Z`);

/** The later of two moments: a device clock set in the past never undoes the build day. */
export const laterOf = (built, now) => (now.getTime() > built.getTime() ? now : built);

/**
 * Today, for anything a page shows by date: commencement badges, where "today"
 * falls on a timeline. The first render uses the day the site was built, so it
 * matches the prerendered HTML and hydration has nothing to correct; once
 * mounted it moves to the reader's day, and never to a day before the build.
 */
export function useToday() {
  const [today, setToday] = useState(BUILD_DAY);
  useEffect(() => setToday(laterOf(BUILD_DAY, new Date())), []);
  return today;
}
