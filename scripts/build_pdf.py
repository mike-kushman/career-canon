#!/usr/bin/env python3
"""Append compensation and work-mode figures to the unchanged public ledger PDF.

Usage:
    python3 scripts/build_pdf.py [data.json] [base-ledger.pdf]

With no arguments, the script reads both artifacts from the canonical public
job-hunt-tracker site. The original PDF pages are copied first, without
restyling or re-pagination. Career Canon's visual appendix follows them.
"""

from __future__ import annotations

import io
import json
import math
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "public" / "Job_Hunt_Ledger.pdf"
COMPAT_OUTPUT = ROOT / "public" / "Career_Canon.pdf"
UPSTREAM_DATA = "https://mike-kushman.github.io/job-hunt-tracker/data.json"
UPSTREAM_PDF = (
    "https://mike-kushman.github.io/job-hunt-tracker/Job_Hunt_Ledger.pdf"
)

PAGE_W, PAGE_H = letter
MARGIN = 38
INK = HexColor("#1A1A1A")
MUTED = HexColor("#5D636B")
FAINT = HexColor("#8B9096")
LINE = HexColor("#D7DADF")
PALE = HexColor("#F2F4F7")
BLUE = HexColor("#2C64A3")
BLUE_PALE = HexColor("#DDE8F5")
GREY = HexColor("#9AA3AE")
GREY_PALE = HexColor("#E7EAEE")
WHITE = HexColor("#FFFFFF")


def fetch_bytes(url: str) -> bytes:
    bucket = int(datetime.now().timestamp() // 300)
    separator = "&" if "?" in url else "?"
    request = urllib.request.Request(
        f"{url}{separator}cb={bucket}",
        headers={"Accept": "*/*", "User-Agent": "Career-Canon-PDF/1.0"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def load_inputs() -> tuple[dict, bytes]:
    if len(sys.argv) > 1:
        ledger = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    else:
        ledger = json.loads(fetch_bytes(UPSTREAM_DATA))

    if len(sys.argv) > 2:
        base_pdf = Path(sys.argv[2]).read_bytes()
    else:
        base_pdf = fetch_bytes(UPSTREAM_PDF)

    if not base_pdf.startswith(b"%PDF"):
        raise SystemExit("The upstream ledger PDF was not a valid PDF.")
    return ledger, base_pdf


def flatten(ledger: dict) -> list[dict]:
    return [
        row
        for section in ledger.get("sections", [])
        for row in section.get("rows", [])
    ]


def salary_value(base: str, token: str) -> float:
    value = float(token.replace(",", ""))
    return value * 1000 if "k" in base.lower() or value < 1000 else value


def parse_salary(raw: str) -> dict | None:
    if (
        not raw
        or raw == "—"
        or re.search(r"€|£|/\s*(hr|hour)|hourly", raw, re.I)
        or "$" not in raw
    ):
        return None
    base = raw.split("+")[0].strip()
    match = re.search(
        r"\$\s*([\d,.]+)\s*[kK]?\s*(?:[–—-]\s*\$?\s*([\d,.]+)\s*[kK]?)?",
        base,
    )
    if not match:
        return None
    low = salary_value(base, match.group(1))
    high = salary_value(base, match.group(2)) if match.group(2) else low
    if low < 50000 or high > 1000000 or high < low:
        return None
    return {"min": low, "max": high, "mid": (low + high) / 2}


def work_mode(location: str) -> str:
    if not location or location == "—":
        return "Not recorded"
    if re.search(r"\bhybrid\b", location, re.I):
        return "Hybrid"
    if re.search(r"\bremote\b|remote-friendly|distributed", location, re.I):
        return "Remote / flexible"
    if re.search(
        r"on[- ]?site|in[- ]?person|office five|office 5d", location, re.I
    ):
        return "On-site"
    return "Location listed"


def median(values: list[float]) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def money(value: float) -> str:
    thousands = value / 1000
    if float(thousands).is_integer():
        return f"${int(thousands)}K"
    return f"${thousands:.1f}K"


def fit_text(text: str, width: float, font: str, size: float) -> str:
    text = str(text)
    if stringWidth(text, font, size) <= width:
        return text
    suffix = "..."
    while text and stringWidth(text + suffix, font, size) > width:
        text = text[:-1]
    return text + suffix


def page_header(
    canvas: Canvas, title: str, subtitle: str, appendix_page: int
) -> None:
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 8)
    canvas.drawString(MARGIN, PAGE_H - 37, "VISUAL APPENDIX")
    canvas.setFillColor(BLUE)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.drawRightString(
        PAGE_W - MARGIN, PAGE_H - 37, "COMPENSATION & WORK MODE"
    )
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, PAGE_H - 45, PAGE_W - MARGIN, PAGE_H - 45)
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 21)
    canvas.drawString(MARGIN, PAGE_H - 72, title)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN, PAGE_H - 87, subtitle)

    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, 26, PAGE_W - MARGIN, 26)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(
        MARGIN,
        14,
        "ADDITIVE FIGURES - ORIGINAL LEDGER PAGES ABOVE ARE UNCHANGED",
    )
    canvas.drawRightString(
        PAGE_W - MARGIN, 14, f"VISUAL APPENDIX {appendix_page}"
    )


def draw_kpi(
    canvas: Canvas, x: float, y: float, width: float, value: str, label: str
) -> None:
    canvas.setFillColor(WHITE)
    canvas.setStrokeColor(LINE)
    canvas.roundRect(x, y, width, 57, 5, fill=1, stroke=1)
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 17)
    canvas.drawString(x + 10, y + 30, value)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica-Bold", 6.5)
    canvas.drawString(x + 10, y + 13, label.upper())


def draw_hbar(
    canvas: Canvas,
    x: float,
    y: float,
    label: str,
    value: int,
    maximum: int,
    width: float,
    color=BLUE,
) -> None:
    label_w = 108
    count_w = 24
    track_w = width - label_w - count_w
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(x, y + 3, label)
    canvas.setFillColor(PALE)
    canvas.roundRect(x + label_w, y, track_w, 12, 3, fill=1, stroke=0)
    canvas.setFillColor(color)
    canvas.roundRect(
        x + label_w,
        y,
        max(2, track_w * value / max(1, maximum)),
        12,
        3,
        fill=1,
        stroke=0,
    )
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawRightString(x + width, y + 3, str(value))


def draw_summary(canvas: Canvas, rows: list[dict], appendix_page: int) -> None:
    bands = [
        {"row": row, "band": band}
        for row in rows
        if (band := parse_salary(row.get("salary", "")))
    ]
    listed = sum(
        bool(row.get("salary")) and row.get("salary") != "—" for row in rows
    )
    lows = [item["band"]["min"] for item in bands]
    highs = [item["band"]["max"] for item in bands]
    mids = [item["band"]["mid"] for item in bands]
    over_200 = sum(item["band"]["max"] >= 200000 for item in bands)

    page_header(
        canvas,
        "Compensation at a glance",
        "Only explicit ledger values are counted; missing and ambiguous values remain visible.",
        appendix_page,
    )

    gap = 8
    kpi_w = (PAGE_W - 2 * MARGIN - 4 * gap) / 5
    kpis = [
        (str(listed), "Comp listed"),
        (str(len(bands)), "Annual USD"),
        (f"{money(median(lows))}-{money(median(highs))}", "Median range"),
        (money(median(mids)), "Median midpoint"),
        (str(over_200), "$200K+ ceilings"),
    ]
    y = PAGE_H - 164
    for index, (value, label) in enumerate(kpis):
        draw_kpi(canvas, MARGIN + index * (kpi_w + gap), y, kpi_w, value, label)

    # Compensation coverage
    section_y = PAGE_H - 205
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 12)
    canvas.drawString(MARGIN, section_y, "Compensation coverage")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(
        MARGIN,
        section_y - 14,
        "Every application appears in exactly one coverage bucket.",
    )

    coverage = [
        ("Annual USD figures", len(bands), BLUE),
        ("Listed, not comparable", listed - len(bands), GREY),
        ("Not recorded", len(rows) - listed, HexColor("#C9CDD2")),
    ]
    bar_y = section_y - 47
    total_w = PAGE_W - 2 * MARGIN
    cursor = MARGIN
    for _label, value, color in coverage:
        width = total_w * value / max(1, len(rows))
        canvas.setFillColor(color)
        canvas.rect(cursor, bar_y, max(1, width), 22, fill=1, stroke=0)
        cursor += width
    legend_y = bar_y - 20
    for index, (label, value, color) in enumerate(coverage):
        x = MARGIN + index * 170
        canvas.setFillColor(color)
        canvas.roundRect(x, legend_y, 8, 8, 2, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.drawString(x + 13, legend_y + 1, f"{value} {label}")

    # Work mode
    section_y = legend_y - 47
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 12)
    canvas.drawString(MARGIN, section_y, "Where the work happens")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(
        MARGIN,
        section_y - 14,
        "Classified only from the written location field; no missing mode is inferred.",
    )
    mode_order = [
        "Remote / flexible",
        "Hybrid",
        "On-site",
        "Location listed",
        "Not recorded",
    ]
    modes = Counter(work_mode(row.get("location", "")) for row in rows)
    maximum = max(modes.values(), default=1)
    y = section_y - 43
    for label in mode_order:
        draw_hbar(
            canvas,
            MARGIN,
            y,
            label,
            modes[label],
            maximum,
            PAGE_W - 2 * MARGIN,
            GREY if label == "Not recorded" else BLUE,
        )
        y -= 23

    # Salary midpoint histogram
    section_y = y - 17
    canvas.setFillColor(INK)
    canvas.setFont("Times-Bold", 12)
    canvas.drawString(MARGIN, section_y, "Annual USD midpoint distribution")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(
        MARGIN,
        section_y - 14,
        "Midpoints summarize written ranges; they are not offers or expected total compensation.",
    )
    buckets = [
        ("Under $125K", lambda value: value < 125000),
        ("$125K-$149K", lambda value: 125000 <= value < 150000),
        ("$150K-$174K", lambda value: 150000 <= value < 175000),
        ("$175K-$199K", lambda value: 175000 <= value < 200000),
        ("$200K-$224K", lambda value: 200000 <= value < 225000),
        ("$225K+", lambda value: value >= 225000),
    ]
    bucket_counts = [
        (label, sum(check(value) for value in mids)) for label, check in buckets
    ]
    maximum = max((value for _, value in bucket_counts), default=1)
    y = section_y - 43
    for label, value in bucket_counts:
        draw_hbar(
            canvas,
            MARGIN,
            y,
            label,
            value,
            maximum,
            PAGE_W - 2 * MARGIN,
        )
        y -= 21

    canvas.setFillColor(GREY_PALE)
    canvas.roundRect(MARGIN, 42, PAGE_W - 2 * MARGIN, 39, 5, fill=1, stroke=0)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    note = (
        "Limits: equity and bonuses are not converted to cash; hourly and non-USD "
        "figures are excluded; missing salaries and work modes are never guessed."
    )
    canvas.drawString(MARGIN + 10, 59, note)


def draw_salary_map(
    canvas: Canvas,
    items: list[dict],
    page_items: list[dict],
    appendix_page: int,
    part: int,
    parts: int,
) -> None:
    low = min(item["band"]["min"] for item in items)
    high = max(item["band"]["max"] for item in items)
    domain_min = math.floor(low / 25000) * 25000
    domain_max = math.ceil(high / 25000) * 25000
    span = max(1, domain_max - domain_min)

    page_header(
        canvas,
        f"Listed salary ranges ({part} of {parts})",
        "Sorted by midpoint; raw ledger wording remains at right.",
        appendix_page,
    )

    company_x = MARGIN
    plot_x = 205
    plot_w = 225
    raw_x = 443
    top_y = PAGE_H - 118
    row_h = 21.5

    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica-Bold", 6)
    canvas.drawString(company_x, top_y + 21, "COMPANY / ROLE")
    canvas.drawString(plot_x, top_y + 21, "ANNUAL CASH RANGE")
    canvas.drawString(raw_x, top_y + 21, "LEDGER VALUE")

    for percent in (0, 25, 50, 75, 100):
        x = plot_x + plot_w * percent / 100
        canvas.setStrokeColor(LINE)
        canvas.line(x, 44, x, top_y + 4)
        canvas.setFillColor(FAINT)
        canvas.setFont("Helvetica", 5.7)
        label = money(domain_min + span * percent / 100)
        canvas.drawCentredString(x, top_y + 9, label)

    y = top_y - 10
    for item in page_items:
        row = item["row"]
        band = item["band"]
        canvas.setStrokeColor(LINE)
        canvas.line(MARGIN, y - 7, PAGE_W - MARGIN, y - 7)

        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 6.7)
        canvas.drawString(
            company_x,
            y + 3,
            fit_text(row.get("company", ""), 145, "Helvetica-Bold", 6.7),
        )
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 5.7)
        canvas.drawString(
            company_x,
            y - 5,
            fit_text(row.get("role", ""), 145, "Helvetica", 5.7),
        )

        left = plot_x + (band["min"] - domain_min) / span * plot_w
        right = plot_x + (band["max"] - domain_min) / span * plot_w
        middle = plot_x + (band["mid"] - domain_min) / span * plot_w
        canvas.setFillColor(BLUE_PALE)
        canvas.roundRect(
            left,
            y - 3,
            max(2, right - left),
            9,
            3,
            fill=1,
            stroke=0,
        )
        canvas.setStrokeColor(BLUE)
        canvas.line(left, y + 1.5, right, y + 1.5)
        canvas.setFillColor(INK)
        canvas.rect(middle - 0.7, y - 5, 1.4, 13, fill=1, stroke=0)

        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 5.9)
        canvas.drawString(
            raw_x,
            y,
            fit_text(row.get("salary", ""), PAGE_W - MARGIN - raw_x, "Helvetica", 5.9),
        )
        y -= row_h


def build_appendix(ledger: dict) -> bytes:
    rows = flatten(ledger)
    items = [
        {"row": row, "band": band}
        for row in rows
        if (band := parse_salary(row.get("salary", "")))
    ]
    items.sort(key=lambda item: item["band"]["mid"], reverse=True)

    buffer = io.BytesIO()
    canvas = Canvas(buffer, pagesize=letter, pageCompression=1)
    draw_summary(canvas, rows, 1)
    canvas.showPage()

    page_size = 29
    pages = [
        items[index : index + page_size]
        for index in range(0, len(items), page_size)
    ]
    for index, page_items in enumerate(pages, start=1):
        draw_salary_map(
            canvas,
            items,
            page_items,
            appendix_page=index + 1,
            part=index,
            parts=len(pages),
        )
        canvas.showPage()

    canvas.save()
    return buffer.getvalue()


def merge_pdf(base_pdf: bytes, appendix_pdf: bytes) -> tuple[bytes, int, int]:
    base = PdfReader(io.BytesIO(base_pdf))
    appendix = PdfReader(io.BytesIO(appendix_pdf))
    writer = PdfWriter()
    for page in base.pages:
        writer.add_page(page)
    for page in appendix.pages:
        writer.add_page(page)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue(), len(base.pages), len(appendix.pages)


def main() -> int:
    ledger, base_pdf = load_inputs()
    rows = flatten(ledger)
    if len(rows) != ledger["meta"]["scoreboard"]["applications_in"]:
        raise SystemExit("Ledger row count does not match applications_in.")

    appendix_pdf = build_appendix(ledger)
    combined, base_pages, appendix_pages = merge_pdf(base_pdf, appendix_pdf)
    OUTPUT.write_bytes(combined)
    COMPAT_OUTPUT.write_bytes(combined)

    reopened = PdfReader(io.BytesIO(combined))
    expected = base_pages + appendix_pages
    if len(reopened.pages) != expected:
        raise SystemExit("Combined PDF page count did not validate.")

    print(f"rows             {len(rows)}")
    print(f"original pages   {base_pages}")
    print(f"appendix pages   {appendix_pages}")
    print(f"combined pages   {len(reopened.pages)}")
    print(f"pdf              {OUTPUT}")
    print(f"compatibility    {COMPAT_OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
