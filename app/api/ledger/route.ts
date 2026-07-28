import { NextResponse } from "next/server";
import type { Ledger } from "../../../lib/ledger";

const PRIMARY_SOURCE =
  process.env.LEDGER_SOURCE_URL ??
  "https://mike-kushman.github.io/job-hunt-tracker/data.json";
const FALLBACK_SOURCE =
  "https://raw.githubusercontent.com/mike-kushman/job-hunt-tracker/main/data.json";

function isLedger(value: unknown): value is Ledger {
  if (!value || typeof value !== "object") return false;
  const ledger = value as Partial<Ledger>;
  return Boolean(
    ledger.meta?.scoreboard &&
      typeof ledger.meta.updated === "string" &&
      Array.isArray(ledger.sections) &&
      ledger.sections.every(
        (section) =>
          section &&
          typeof section.title === "string" &&
          Array.isArray(section.rows),
      ),
  );
}

async function readSource(url: string) {
  const bucket = Math.floor(Date.now() / (5 * 60 * 1000));
  const separator = url.includes("?") ? "&" : "?";
  const response = await fetch(`${url}${separator}cb=${bucket}`, {
    cache: "no-store",
    headers: { accept: "application/json" },
  });
  if (!response.ok) throw new Error(`Source returned ${response.status}`);
  const ledger = (await response.json()) as unknown;
  if (!isLedger(ledger)) throw new Error("Source did not match the ledger schema");
  return ledger;
}

export async function GET() {
  let source = PRIMARY_SOURCE;
  try {
    let ledger: Ledger;
    try {
      ledger = await readSource(PRIMARY_SOURCE);
    } catch {
      source = FALLBACK_SOURCE;
      ledger = await readSource(FALLBACK_SOURCE);
    }
    return NextResponse.json(
      { ledger, source, fetchedAt: new Date().toISOString() },
      {
        headers: {
          "Cache-Control": "public, max-age=0, s-maxage=60, stale-while-revalidate=300",
        },
      },
    );
  } catch {
    return NextResponse.json(
      { error: "The verified ledger is temporarily unavailable." },
      { status: 502 },
    );
  }
}
