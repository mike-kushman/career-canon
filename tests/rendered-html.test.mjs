import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";
import test from "node:test";

const root = new URL("../", import.meta.url);

async function render() {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request("http://localhost/", {
      headers: { accept: "text/html" },
    }),
    {
      ASSETS: {
        fetch: async () => new Response("Not found", { status: 404 }),
      },
    },
    {
      waitUntil() {},
      passThroughOnException() {},
    },
  );
}

test("server-renders the Career Canon shell", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /Career Canon/);
  assert.match(html, /Loading the verified ledger/);
  assert.doesNotMatch(html, /codex-preview|Your site is taking shape|Starter Project/);
});

test("ships the analytical PDF and removes starter preview assets", async () => {
  const [page, layout, packageJson, pdf] = await Promise.all([
    readFile(new URL("../app/page.tsx", import.meta.url), "utf8"),
    readFile(new URL("../app/layout.tsx", import.meta.url), "utf8"),
    readFile(new URL("../package.json", import.meta.url), "utf8"),
    access(new URL("../public/Career_Canon.pdf", import.meta.url)),
  ]);

  assert.equal(pdf, undefined);
  assert.match(page, /Salary map/);
  assert.match(page, /Work-mode mix/);
  assert.match(page, /Career_Canon\.pdf/);
  assert.match(layout, /Career Canon — Michael Kushman/);
  assert.match(packageJson, /"name": "career-canon"/);
  await assert.rejects(access(new URL("app/_sites-preview", root)));
});
