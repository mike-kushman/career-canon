export type Scoreboard = {
  applications_in: number;
  ats_confirmations: number;
  live_conversations: number;
  human_replies: number;
  rejections: number;
  in_pipeline: number;
  backlog: number;
};

export type LedgerRow = {
  company: string;
  role: string;
  salary: string;
  location: string;
  status: string;
  date: string;
  note: string;
  url: string;
};

export type Ledger = {
  meta: {
    name: string;
    subtitle: string;
    updated: string;
    scoreboard: Scoreboard;
    counting_rule: string;
  };
  sections: {
    title: string;
    rows: LedgerRow[];
  }[];
  standing_rules: string;
};

export type StatusKey =
  | "conversation"
  | "confirmed"
  | "submitted"
  | "rejected";

export type SalaryBand = {
  min: number;
  max: number;
  mid: number;
  kind: "range" | "floor" | "point";
};

export function flattenRows(ledger: Ledger) {
  return ledger.sections.flatMap((section) => section.rows);
}

export function statusKey(status: string): StatusKey {
  const normalized = status.toLowerCase();
  if (normalized.includes("conversation")) return "conversation";
  if (normalized.includes("rejected")) return "rejected";
  if (status.includes("✓")) return "confirmed";
  return "submitted";
}

function salaryValue(raw: string, token: string) {
  const cleaned = Number(token.replace(/,/g, ""));
  if (!Number.isFinite(cleaned)) return 0;
  const tokenHasK = /k/i.test(raw);
  return tokenHasK || cleaned < 1000 ? cleaned * 1000 : cleaned;
}

export function parseSalary(raw: string): SalaryBand | null {
  if (!raw || raw === "—" || /\/\s*(hr|hour)|hourly/i.test(raw)) return null;
  const base = raw.split("+")[0].trim();
  const match = base.match(
    /\$\s*([\d,.]+)\s*[kK]?\s*(?:[–—-]\s*\$?\s*([\d,.]+)\s*[kK]?)?/,
  );
  if (!match) return null;
  const min = salaryValue(base, match[1]);
  const hasRange = Boolean(match[2]);
  const max = hasRange ? salaryValue(base, match[2]) : min;
  if (min < 50000 || max > 1000000 || max < min) return null;
  const kind = hasRange ? "range" : /\+|starting|from|min/i.test(raw) ? "floor" : "point";
  return { min, max, mid: (min + max) / 2, kind };
}

export function formatMoney(value: number) {
  if (!value) return "—";
  const thousands = value / 1000;
  return `$${Number.isInteger(thousands) ? thousands : thousands.toFixed(1)}K`;
}

export function workMode(location: string) {
  if (!location || location === "—") return "Not recorded";
  const normalized = location.toLowerCase();
  const remote = /\bremote\b|remote-friendly|distributed/.test(normalized);
  const hybrid = /\bhybrid\b/.test(normalized);
  const onsite = /on[- ]?site|in[- ]?person|office 5d|office five/.test(normalized);
  if (hybrid) return "Hybrid";
  if (remote) return "Remote / flexible";
  if (onsite) return "On-site";
  return "Location listed";
}
