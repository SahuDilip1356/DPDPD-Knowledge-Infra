import { useEffect, useState } from "react";

/**
 * null until the page has hydrated, then whether the screen is at most 900px
 * wide: where the law's words open under the sentence, not beside it. The
 * stylesheets use the same width.
 */
export function useNarrow() {
  const [narrow, setNarrow] = useState(null);
  useEffect(() => {
    const q = window.matchMedia("(max-width: 900px)");
    const read = () => setNarrow(q.matches);
    read();
    q.addEventListener("change", read);
    return () => q.removeEventListener("change", read);
  }, []);
  return narrow;
}
