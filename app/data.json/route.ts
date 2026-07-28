import { NextResponse } from "next/server";
import { GET as getLedgerEnvelope } from "../api/ledger/route";

export async function GET() {
  const response = await getLedgerEnvelope();
  if (!response.ok) {
    return NextResponse.json(
      { error: "The verified ledger is temporarily unavailable." },
      { status: response.status },
    );
  }

  const payload = (await response.json()) as { ledger: unknown };
  return NextResponse.json(payload.ledger, {
    headers: {
      "Cache-Control":
        "public, max-age=0, s-maxage=60, stale-while-revalidate=300",
    },
  });
}
