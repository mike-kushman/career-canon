"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  flattenRows,
  formatMoney,
  parseSalary,
  statusKey,
  workMode,
  type Ledger,
  type LedgerRow,
  type StatusKey,
} from "../lib/ledger";

type Payload = {
  ledger: Ledger;
  fetchedAt: string;
  source: string;
};

type Tab = "overview" | "salary" | "ledger";

const STATUS_LABELS: Record<StatusKey, string> = {
  conversation: "Conversation",
  confirmed: "Confirmed",
  submitted: "Submitted",
  rejected: "Rejected",
};

const STATUS_ORDER: StatusKey[] = [
  "conversation",
  "confirmed",
  "submitted",
  "rejected",
];

const MODE_ORDER = [
  "Remote / flexible",
  "Hybrid",
  "On-site",
  "Location listed",
  "Not recorded",
];

function median(values: number[]) {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2
    ? sorted[middle]
    : (sorted[middle - 1] + sorted[middle]) / 2;
}

function pct(value: number, total: number) {
  return total ? Math.round((value / total) * 100) : 0;
}

function daysSince(date: string) {
  const [month, day] = date.split("/").map(Number);
  if (!month || !day) return null;
  const then = new Date(2026, month - 1, day);
  return Math.max(
    0,
    Math.floor((Date.now() - then.getTime()) / (1000 * 60 * 60 * 24)),
  );
}

function SalaryRail({
  row,
  domainMin,
  domainMax,
}: {
  row: LedgerRow;
  domainMin: number;
  domainMax: number;
}) {
  const band = parseSalary(row.salary);
  if (!band) return null;
  const span = domainMax - domainMin;
  const left = Math.max(0, ((band.min - domainMin) / span) * 100);
  const right = Math.min(100, ((band.max - domainMin) / span) * 100);
  const width = Math.max(1.5, right - left);

  return (
    <article className="salary-row">
      <div className="salary-identity">
        <strong>{row.company}</strong>
        <span>{row.role}</span>
      </div>
      <div className="salary-plot">
        <div className="salary-track" aria-hidden="true">
          <span
            className={`salary-range ${band.kind}`}
            style={{ left: `${left}%`, width: `${width}%` }}
          />
          <span
            className="salary-mid"
            style={{ left: `${Math.min(100, Math.max(0, ((band.mid - domainMin) / span) * 100))}%` }}
          />
        </div>
        <span className="salary-raw">{row.salary}</span>
      </div>
    </article>
  );
}

function StatusChip({ status }: { status: string }) {
  const key = statusKey(status);
  return <span className={`status-chip ${key}`}>{status}</span>;
}

function LedgerTable({ rows }: { rows: LedgerRow[] }) {
  return (
    <div className="table-shell">
      <table>
        <thead>
          <tr>
            <th>Company / role</th>
            <th>Compensation</th>
            <th>Location</th>
            <th>Status</th>
            <th>Sent</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={`${row.company}-${row.role}-${row.date}-${index}`}>
              <td>
                <strong>
                  {row.url ? (
                    <a href={row.url} target="_blank" rel="noreferrer">
                      {row.company}
                    </a>
                  ) : (
                    row.company
                  )}
                </strong>
                <span>{row.role}</span>
              </td>
              <td>{row.salary === "—" ? "Not posted" : row.salary}</td>
              <td>{row.location === "—" ? "Not recorded" : row.location}</td>
              <td>
                <StatusChip status={row.status} />
              </td>
              <td>{row.date}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && (
        <div className="empty-state">No applications match these filters.</div>
      )}
    </div>
  );
}

export default function Home() {
  const [payload, setPayload] = useState<Payload | null>(null);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [tab, setTab] = useState<Tab>("overview");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("All statuses");
  const [mode, setMode] = useState("All work modes");

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const response = await fetch("/api/ledger", { cache: "no-store" });
      if (!response.ok) throw new Error(`Ledger source returned ${response.status}`);
      const next = (await response.json()) as Payload;
      setPayload(next);
      setError("");
    } catch {
      setError("Live data is temporarily unavailable. The last good view is preserved.");
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(() => void refresh(), 0);
    const interval = window.setInterval(refresh, 60 * 60 * 1000);
    const onVisibility = () => {
      if (document.visibilityState === "visible") void refresh();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(interval);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [refresh]);

  const rows = useMemo(
    () => (payload ? flattenRows(payload.ledger) : []),
    [payload],
  );

  const salaryRows = useMemo(
    () =>
      rows
        .filter((row) => parseSalary(row.salary))
        .sort(
          (a, b) =>
            (parseSalary(b.salary)?.mid ?? 0) -
            (parseSalary(a.salary)?.mid ?? 0),
        ),
    [rows],
  );

  const salaryBands = useMemo(
    () => salaryRows.map((row) => parseSalary(row.salary)!),
    [salaryRows],
  );

  const salaryDomain = useMemo(() => {
    const minimum = Math.min(...salaryBands.map((band) => band.min), 100000);
    const maximum = Math.max(...salaryBands.map((band) => band.max), 250000);
    return {
      min: Math.floor(minimum / 25000) * 25000,
      max: Math.ceil(maximum / 25000) * 25000,
    };
  }, [salaryBands]);

  const statusCounts = useMemo(() => {
    const counts = {
      conversation: 0,
      confirmed: 0,
      submitted: 0,
      rejected: 0,
    } satisfies Record<StatusKey, number>;
    rows.forEach((row) => {
      counts[statusKey(row.status)] += 1;
    });
    return counts;
  }, [rows]);

  const modeCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    rows.forEach((row) => {
      const key = workMode(row.location);
      counts[key] = (counts[key] ?? 0) + 1;
    });
    return counts;
  }, [rows]);

  const cadence = useMemo(() => {
    const counts: Record<string, number> = {};
    rows.forEach((row) => {
      counts[row.date] = (counts[row.date] ?? 0) + 1;
    });
    return Object.entries(counts).sort((a, b) => {
      const [am, ad] = a[0].split("/").map(Number);
      const [bm, bd] = b[0].split("/").map(Number);
      return am - bm || ad - bd;
    });
  }, [rows]);

  const filteredRows = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return rows.filter((row) => {
      const matchesText =
        !normalized ||
        [row.company, row.role, row.salary, row.location, row.note]
          .join(" ")
          .toLowerCase()
          .includes(normalized);
      const matchesStatus =
        status === "All statuses" ||
        STATUS_LABELS[statusKey(row.status)] === status;
      const matchesMode =
        mode === "All work modes" || workMode(row.location) === mode;
      return matchesText && matchesStatus && matchesMode;
    });
  }, [mode, query, rows, status]);

  const medianLow = median(salaryBands.map((band) => band.min));
  const medianHigh = median(salaryBands.map((band) => band.max));
  const medianMid = median(salaryBands.map((band) => band.mid));
  const salaryKnown = rows.filter((row) => row.salary !== "—").length;
  const equityMentioned = rows.filter((row) =>
    /equity|\beq\b|%/i.test(row.salary),
  ).length;
  const highCeiling = salaryBands.filter((band) => band.max >= 200000).length;
  const peak = Math.max(...cadence.map(([, count]) => count), 1);
  const staleRows = rows.filter((row) => {
    const waiting = daysSince(row.date);
    return waiting !== null && waiting >= 7 && statusKey(row.status) === "submitted";
  }).length;

  if (!payload) {
    return (
      <main className="loading-screen">
        <div className="loading-mark">CC</div>
        <p>{error || "Loading the verified ledger…"}</p>
      </main>
    );
  }

  return (
    <main>
      <header className="site-header">
        <div className="brand">
          <span className="brand-mark">CC</span>
          <div>
            <p className="eyebrow">Michael Kushman</p>
            <h1>Career Canon</h1>
          </div>
        </div>
        <div className="freshness">
          <span className={`live-dot ${refreshing ? "refreshing" : ""}`} />
          <span>
            Live ledger · checked{" "}
            {new Date(payload.fetchedAt).toLocaleTimeString([], {
              hour: "numeric",
              minute: "2-digit",
            })}
          </span>
          <button type="button" onClick={() => void refresh()}>
            Refresh
          </button>
          <a href="/Career_Canon.pdf" target="_blank" rel="noreferrer">
            PDF
          </a>
        </div>
      </header>

      {error && <div className="error-banner">{error}</div>}

      <section className="hero">
        <div>
          <p className="eyebrow">Verified applications, compensation, and follow-through</p>
          <h2>
            A job search is a portfolio of <em>decisions</em>, not a pile of forms.
          </h2>
          <p className="hero-copy">
            The original ledger remains the evidence layer. Career Canon turns
            the same facts into a fast way to compare pay, place, momentum, and
            outcome without inventing what the source does not know.
          </p>
        </div>
        <div className="hero-aside">
          <span className="big-number">{rows.length}</span>
          <span>verified applications</span>
          <p>{payload.ledger.meta.updated}</p>
        </div>
      </section>

      <section className="kpi-grid" aria-label="Key figures">
        <article>
          <span className="kpi-label">Median stated range</span>
          <strong>
            {formatMoney(medianLow)}–{formatMoney(medianHigh)}
          </strong>
          <small>{salaryRows.length} parseable annual salaries</small>
        </article>
        <article>
          <span className="kpi-label">Median midpoint</span>
          <strong>{formatMoney(medianMid)}</strong>
          <small>derived from posted ranges only</small>
        </article>
        <article>
          <span className="kpi-label">Human engagement</span>
          <strong>{statusCounts.conversation}</strong>
          <small>{pct(statusCounts.conversation, rows.length)}% of applications</small>
        </article>
        <article>
          <span className="kpi-label">Compensation coverage</span>
          <strong>{pct(salaryKnown, rows.length)}%</strong>
          <small>{salaryKnown} of {rows.length} include pay details</small>
        </article>
      </section>

      <nav className="tabs" aria-label="Career Canon views">
        {(
          [
            ["overview", "Decision view"],
            ["salary", "Salary map"],
            ["ledger", `Every application · ${rows.length}`],
          ] as [Tab, string][]
        ).map(([key, label]) => (
          <button
            type="button"
            key={key}
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </nav>

      {tab === "overview" && (
        <div className="overview-grid">
          <section className="panel salary-preview">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Compensation landscape</p>
                <h3>Highest stated salary bands</h3>
              </div>
              <button type="button" className="text-button" onClick={() => setTab("salary")}>
                Open full map
              </button>
            </div>
            <div className="axis-labels">
              <span>{formatMoney(salaryDomain.min)}</span>
              <span>{formatMoney((salaryDomain.min + salaryDomain.max) / 2)}</span>
              <span>{formatMoney(salaryDomain.max)}</span>
            </div>
            <div className="salary-list compact">
              {salaryRows.slice(0, 8).map((row) => (
                <SalaryRail
                  key={`${row.company}-${row.role}`}
                  row={row}
                  domainMin={salaryDomain.min}
                  domainMax={salaryDomain.max}
                />
              ))}
            </div>
            <p className="method-note">
              Ranges are parsed from the ledger’s raw compensation text.
              Equity and bonus are shown in the row but never converted into
              invented cash values.
            </p>
          </section>

          <aside className="panel quick-read">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Quick read</p>
                <h3>What is measurable now</h3>
              </div>
            </div>
            <dl>
              <div>
                <dt>Ceiling at $200K+</dt>
                <dd>{highCeiling}</dd>
              </div>
              <div>
                <dt>Equity mentioned</dt>
                <dd>{equityMentioned}</dd>
              </div>
              <div>
                <dt>Still waiting 7+ days</dt>
                <dd>{staleRows}</dd>
              </div>
              <div>
                <dt>ATS confirmations, cumulative</dt>
                <dd>{payload.ledger.meta.scoreboard.ats_confirmations}</dd>
              </div>
            </dl>
          </aside>

          <section className="panel cadence-panel">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Cadence</p>
                <h3>Applications by day</h3>
              </div>
              <span>{rows.length} total</span>
            </div>
            <div className="cadence-chart">
              {cadence.map(([date, count]) => (
                <div className="cadence-col" key={date}>
                  <span className="cadence-value">{count}</span>
                  <div className="cadence-track">
                    <span style={{ height: `${Math.max(4, (count / peak) * 100)}%` }} />
                  </div>
                  <span className="cadence-date">{date}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="panel status-panel">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Current state</p>
                <h3>Where every application stands</h3>
              </div>
            </div>
            <div className="status-stack" aria-label="Status distribution">
              {STATUS_ORDER.map((key) => (
                <span
                  key={key}
                  className={key}
                  style={{ width: `${pct(statusCounts[key], rows.length)}%` }}
                  title={`${STATUS_LABELS[key]}: ${statusCounts[key]}`}
                />
              ))}
            </div>
            <div className="status-legend">
              {STATUS_ORDER.map((key) => (
                <div key={key}>
                  <span className={`legend-dot ${key}`} />
                  <span>{STATUS_LABELS[key]}</span>
                  <strong>{statusCounts[key]}</strong>
                </div>
              ))}
            </div>
          </section>

          <section className="panel mode-panel">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Place and presence</p>
                <h3>Work-mode mix</h3>
              </div>
            </div>
            <div className="mode-bars">
              {MODE_ORDER.map((label) => {
                const count = modeCounts[label] ?? 0;
                return (
                  <div key={label}>
                    <span>{label}</span>
                    <div className="mode-track">
                      <span style={{ width: `${pct(count, rows.length)}%` }} />
                    </div>
                    <strong>{count}</strong>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      )}

      {tab === "salary" && (
        <section className="panel salary-full">
          <div className="panel-head salary-head">
            <div>
              <p className="eyebrow">Salary map</p>
              <h3>{salaryRows.length} comparable annual salary entries</h3>
              <p>
                Sorted by midpoint. A dot is a single stated figure; a line is
                a stated range; an arrow-ended rail is a stated floor.
              </p>
            </div>
            <div className="salary-summary">
              <span>Median midpoint</span>
              <strong>{formatMoney(medianMid)}</strong>
            </div>
          </div>
          <div className="axis-labels full">
            {Array.from({ length: 6 }, (_, index) => {
              const value =
                salaryDomain.min +
                ((salaryDomain.max - salaryDomain.min) * index) / 5;
              return <span key={value}>{formatMoney(value)}</span>;
            })}
          </div>
          <div className="salary-list">
            {salaryRows.map((row) => (
              <SalaryRail
                key={`${row.company}-${row.role}`}
                row={row}
                domainMin={salaryDomain.min}
                domainMax={salaryDomain.max}
              />
            ))}
          </div>
          <div className="coverage-callout">
            <strong>{rows.length - salaryRows.length} rows are not plotted.</strong>
            <span>
              They are missing compensation, use nonnumeric language such as
              “competitive,” or do not state an annual USD base. They remain
              visible in the full ledger.
            </span>
          </div>
        </section>
      )}

      {tab === "ledger" && (
        <section className="ledger-view">
          <div className="filter-bar">
            <label>
              <span>Search</span>
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Company, role, salary, location…"
              />
            </label>
            <label>
              <span>Status</span>
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option>All statuses</option>
                {STATUS_ORDER.map((key) => (
                  <option key={key}>{STATUS_LABELS[key]}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Work mode</span>
              <select value={mode} onChange={(event) => setMode(event.target.value)}>
                <option>All work modes</option>
                {MODE_ORDER.map((label) => (
                  <option key={label}>{label}</option>
                ))}
              </select>
            </label>
            <div className="result-count">
              <strong>{filteredRows.length}</strong>
              <span>shown</span>
            </div>
          </div>
          <LedgerTable rows={filteredRows} />
        </section>
      )}

      <footer>
        <div>
          <strong>Career Canon</strong>
          <span>Read-only analytical view of the verified job-application ledger.</span>
        </div>
        <div className="footer-links">
          <a href="/Career_Canon.pdf" target="_blank" rel="noreferrer">
            Download analytical PDF
          </a>
          <a href={payload.source} target="_blank" rel="noreferrer">
            View source data
          </a>
          <a
            href="https://github.com/mike-kushman/job-hunt-tracker"
            target="_blank"
            rel="noreferrer"
          >
            Evidence repository
          </a>
        </div>
      </footer>
    </main>
  );
}
