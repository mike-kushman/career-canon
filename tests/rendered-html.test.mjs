import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";
import test from "node:test";
import vm from "node:vm";

const root = new URL("../", import.meta.url);

async function text(path) {
  return readFile(new URL(path, root), "utf8");
}

test("preserves the original tracker and adds only the requested view", async () => {
  const [baseline, tracker, index] = await Promise.all([
    text("vendor/tracker.html"),
    text("public/tracker.html"),
    text("public/index.html"),
  ]);

  assert.equal(index, tracker);
  assert.match(tracker, /Job Hunt — Michael Kushman/);
  assert.match(tracker, /id="t-over"[^>]*>Overview/);
  assert.match(tracker, /id="t-all"[^>]*>Every application/);
  assert.match(tracker, /id="t-rep"[^>]*>Replies &amp; decisions/);
  assert.match(tracker, /id="t-glo"[^>]*>Glossary/);
  assert.match(tracker, /id="t-vis"[^>]*>Salary &amp; work mode/);
  assert.match(tracker, /Notes \/ Next/);
  assert.match(tracker, /const GLOSSARY =/);
  assert.match(tracker, /Page re-checks the ledger every hour/);
  assert.match(
    tracker,
    /raw\.githubusercontent\.com\/mike-kushman\/job-hunt-tracker\/main\/data\.json/,
  );

  for (const invariant of [
    "--bg: #0f1115",
    "max-width: 1180px",
    "Applications per day",
    "Where all ",
    "How applications were sent",
    "Every application",
    "Replies &amp; decisions",
    "Glossary",
  ]) {
    assert.ok(baseline.includes(invariant));
    assert.ok(tracker.includes(invariant));
  }

  assert.doesNotMatch(
    tracker,
    /Decision view|Career Canon salary and application analytics|Work-mode mix|glasscurrent|chatgpt-team|\/api\/ledger/,
  );
});

test("salary parser stays conservative about comparable annual cash", async () => {
  const tracker = await text("public/tracker.html");
  const script = tracker.match(/<script>([\s\S]*)<\/script>/)?.[1];
  assert.ok(script);

  const element = {
    innerHTML: "",
    textContent: "",
    hidden: true,
    style: {},
    append() {},
    getBoundingClientRect() {
      return { left: 0, right: 0, top: 0, bottom: 0, width: 0, height: 0 };
    },
  };
  const context = vm.createContext({
    document: {
      getElementById() {
        return element;
      },
      addEventListener() {},
      querySelectorAll() {
        return [];
      },
    },
    window: {
      addEventListener() {},
      scrollTo() {},
      scrollY: 0,
      innerWidth: 1200,
    },
    fetch() {
      return new Promise(() => {});
    },
    requestAnimationFrame() {
      return 0;
    },
    setInterval() {
      return 0;
    },
    setTimeout() {
      return 0;
    },
    clearTimeout() {},
    console,
    Promise,
    Date,
    Math,
    Number,
    String,
    Object,
    Array,
    RegExp,
    Set,
    Map,
  });
  vm.runInContext(script, context);

  assert.equal(
    JSON.stringify(
      vm.runInContext(
        "parseSalary('$120–250K + equity and bonus')",
        context,
      ),
    ),
    JSON.stringify({ min: 120000, max: 250000, mid: 185000 }),
  );
  assert.equal(
    vm.runInContext("parseSalary('$80/hour')", context),
    null,
  );
  assert.equal(
    vm.runInContext("parseSalary('€120K–€150K')", context),
    null,
  );
  assert.equal(vm.runInContext("parseSalary('—')", context), null);

  context.fixture = {
    meta: {
      name: "Job Hunt — Michael Kushman",
      subtitle: "Verified application ledger",
      updated: "Test update",
      counting_rule: "Count verified applications.",
      scoreboard: {
        applications_in: 1,
        ats_confirmations: 1,
        live_conversations: 0,
        human_replies: 0,
        rejections: 0,
        in_pipeline: 1,
        backlog: 0,
      },
    },
    standing_rules: "Deduplicate by company and role.",
    sections: [
      {
        title: "JULY 28, 2026 — 1 VERIFIED",
        rows: [
          {
            company: "Maple",
            role: "Design Engineer",
            salary: "$120–250K + equity and bonus",
            location: "New York City, on-site five days per week",
            status: "Submitted ✓",
            date: "7/28",
            note: "Ashby confirmation",
            url: "",
          },
        ],
      },
    ],
  };
  vm.runInContext("render(fixture)", context);
  assert.match(element.innerHTML, /Salary &amp; work mode/);
  assert.match(element.innerHTML, /\$120K–\$250K/);
  assert.match(element.innerHTML, /On-site/);
});

test("ships one combined PDF under both stable URLs", async () => {
  const [ledgerPdf, compatibilityPdf] = await Promise.all([
    readFile(new URL("public/Job_Hunt_Ledger.pdf", root)),
    readFile(new URL("public/Career_Canon.pdf", root)),
  ]);

  assert.equal(ledgerPdf.subarray(0, 4).toString(), "%PDF");
  assert.deepEqual(compatibilityPdf, ledgerPdf);
  assert.ok(ledgerPdf.length > 500_000);
  assert.equal(
    await access(new URL("public/Job_Hunt_Ledger.pdf", root)),
    undefined,
  );
});
