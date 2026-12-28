/* A page that fails to render must stop the build, not ship blank
   (specs/plain-answers/evals-deletion.md, E4). Runs the real script on a tiny site. */
import { describe, it, expect } from "vitest";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { ROOT } from "./helpers/dist.js";

/** Prerenders one page, and the not-found page, with the markup given. */
function build(page, notFound = "<p>Not found</p>") {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "prerender-"));
  try {
    const put = (f, s) => { fs.mkdirSync(path.dirname(path.join(dir, f)), { recursive: true }); fs.writeFileSync(path.join(dir, f), s); };
    put("scripts/prerender.mjs", fs.readFileSync(path.join(ROOT, "scripts/prerender.mjs"), "utf8"));
    put("package.json", '{"type":"module"}');
    put("dist/index.html", '<html><head></head><body><div id="root"></div></body></html>');
    put("dist/.vite/manifest.json", '{"index.html":{"file":"a.js"}}');
    put("dist-ssr/entry-server.js", `const pages = ${JSON.stringify({ "/q": page, "/404": notFound })};
      export const render = (r) => pages[r] ?? "<p>ok</p>"; export const publicRoutes = () => ["/q"];
      export const sitemapRoutes = publicRoutes; export const headFor = () => ""; export const chunksFor = () => [];`);
    const run = spawnSync(process.execPath, [path.join(dir, "scripts/prerender.mjs")], { encoding: "utf8" });
    return { status: run.status, out: run.stdout + run.stderr };
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

describe("a page that did not render", () => {
  // What React leaves in the markup when a component inside Suspense throws.
  const failed = '<!--$!--><template></template><p>Loading</p><!--/$-->';
  it("builds when every page rendered", () => expect(build("<!--$--><p>fine</p><!--/$-->")).toMatchObject({ status: 0 }));
  it("stops the build and names the page", () => {
    const { status, out } = build(failed);
    expect(status).toBe(1);
    expect(out).toContain("✗ /q");
  });
  it("covers the not-found page too", () => expect(build("<p>fine</p>", failed).status).toBe(1));
});
