#!/usr/bin/env python3
import json
import math
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "public" / "Career_Canon.pdf"
SOURCE = "https://mike-kushman.github.io/job-hunt-tracker/data.json"

PAGE_W, PAGE_H = landscape(letter)
MARGIN = 34

PAPER = HexColor("#F4F0E8")
INK = HexColor("#171A1C")
MUTED = HexColor("#656966")
FAINT = HexColor("#9A9A91")
LINE = HexColor("#D4D0C7")
SAND = HexColor("#A77D2F")
SAND_PALE = HexColor("#E9DFC8")
BLUE = HexColor("#4479C4")
GREEN = HexColor("#25865F")
AMBER = HexColor("#B67817")
RED = HexColor("#C34E48")
WHITE = HexColor("#FFFFFF")


def load_ledger():
    if len(sys.argv) > 1:
        return json.loads(Path(sys.argv[1]).read_text())
    bucket = int(datetime.now().timestamp() // 300)
    request = urllib.request.Request(
        f"{SOURCE}?cb={bucket}", headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def flatten(ledger):
    return [row for section in ledger["sections"] for row in section["rows"]]


def status_key(status):
    text = status.lower()
    if "conversation" in text:
        return "conversation"
    if "rejected" in text:
        return "rejected"
    if "✓" in status:
        return "confirmed"
    return "submitted"


def salary_value(base, token):
    number = float(token.replace(",", ""))
    return number * 1000 if "k" in base.lower() or number < 1000 else number


def parse_salary(raw):
    if not raw or raw == "—" or re.search(r"/\s*(hr|hour)|hourly", raw, re.I):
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
    kind = "range" if match.group(2) else "floor" if re.search(r"\+|starting|from|min", raw, re.I) else "point"
    return {"min": low, "max": high, "mid": (low + high) / 2, "kind": kind}


def work_mode(location):
    if not location or location == "—":
        return "Not recorded"
    text = location.lower()
    if re.search(r"\bhybrid\b", text):
        return "Hybrid"
    if re.search(r"\bremote\b|remote-friendly|distributed", text):
        return "Remote / flexible"
    if re.search(r"on[- ]?site|in[- ]?person|office 5d|office five", text):
        return "On-site"
    return "Location listed"


def money(value):
    if not value:
        return "—"
    thousands = value / 1000
    return f"${thousands:.1f}K" if not thousands.is_integer() else f"${int(thousands)}K"


def median(values):
    values = sorted(values)
    if not values:
        return 0
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def fit_text(text, width, font="Helvetica", size=8):
    text = str(text)
    if stringWidth(text, font, size) <= width:
        return text
    suffix = "..."
    while text and stringWidth(text + suffix, font, size) > width:
        text = text[:-1]
    return text + suffix


def set_fill(canvas, color):
    canvas.setFillColor(color)
    canvas.setStrokeColor(color)


def page_background(canvas):
    set_fill(canvas, PAPER)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)


def footer(canvas, page_number, ledger):
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, 22, PAGE_W - MARGIN, 22)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(MARGIN, 10, "CAREER CANON · VERIFIED JOB-APPLICATION LEDGER")
    canvas.drawRightString(
        PAGE_W - MARGIN,
        10,
        f"{ledger['meta']['updated']} · PAGE {page_number}",
    )


def title_block(canvas, kicker, title, subtitle=""):
    canvas.setFillColor(SAND)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.drawString(MARGIN, PAGE_H - 43, kicker.upper())
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 23)
    canvas.drawString(MARGIN, PAGE_H - 70, title)
    if subtitle:
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8.5)
        canvas.drawString(MARGIN, PAGE_H - 86, subtitle)


def draw_kpi(canvas, x, y, width, label, value, note):
    canvas.setFillColor(WHITE)
    canvas.roundRect(x, y, width, 70, 7, fill=1, stroke=0)
    canvas.setStrokeColor(LINE)
    canvas.roundRect(x, y, width, 70, 7, fill=0, stroke=1)
    canvas.setFillColor(SAND)
    canvas.setFont("Helvetica-Bold", 6.5)
    canvas.drawString(x + 12, y + 53, label.upper())
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 19)
    canvas.drawString(x + 12, y + 28, value)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.8)
    canvas.drawString(x + 12, y + 12, fit_text(note, width - 24, size=6.8))


def draw_overview(canvas, ledger, rows, page_number):
    page_background(canvas)
    title_block(
        canvas,
        "Michael Kushman",
        "Career Canon",
        "Verified applications, compensation, place, and follow-through.",
    )

    bands = [(row, parse_salary(row["salary"])) for row in rows]
    bands = [(row, band) for row, band in bands if band]
    lows = [band["min"] for _, band in bands]
    highs = [band["max"] for _, band in bands]
    mids = [band["mid"] for _, band in bands]
    statuses = Counter(status_key(row["status"]) for row in rows)
    salary_known = sum(row["salary"] != "—" for row in rows)

    gap = 10
    kpi_w = (PAGE_W - (2 * MARGIN) - (3 * gap)) / 4
    kpis = [
        (
            "Median listed range",
            f"{money(median(lows))}-{money(median(highs))}",
            f"{len(bands)} parseable annual salaries",
        ),
        ("Median midpoint", money(median(mids)), "posted base ranges only"),
        (
            "Human engagement",
            str(statuses["conversation"]),
            f"{round(statuses['conversation'] / len(rows) * 100)}% of applications",
        ),
        (
            "Comp coverage",
            f"{round(salary_known / len(rows) * 100)}%",
            f"{salary_known} of {len(rows)} include pay details",
        ),
    ]
    for index, item in enumerate(kpis):
        draw_kpi(
            canvas,
            MARGIN + index * (kpi_w + gap),
            PAGE_H - 174,
            kpi_w,
            *item,
        )

    # Status distribution
    left = MARGIN
    top = PAGE_H - 208
    status_width = 354
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(left, top, "CURRENT STATUS")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(left, top - 13, "One segment per current row state; ATS receipts remain cumulative.")

    status_colors = {
        "conversation": GREEN,
        "confirmed": BLUE,
        "submitted": AMBER,
        "rejected": RED,
    }
    status_labels = {
        "conversation": "Conversation",
        "confirmed": "Confirmed now",
        "submitted": "Submitted, no reply",
        "rejected": "Rejected",
    }
    bar_y = top - 43
    cursor = left
    for key in ("conversation", "confirmed", "submitted", "rejected"):
        segment = status_width * statuses[key] / len(rows)
        canvas.setFillColor(status_colors[key])
        canvas.rect(cursor, bar_y, max(1, segment), 20, fill=1, stroke=0)
        cursor += segment
    legend_y = bar_y - 22
    for index, key in enumerate(("conversation", "confirmed", "submitted", "rejected")):
        x = left + (index % 2) * 175
        y = legend_y - (index // 2) * 19
        canvas.setFillColor(status_colors[key])
        canvas.roundRect(x, y, 7, 7, 2, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawString(x + 13, y, f"{statuses[key]} {status_labels[key]}")

    # Work-mode bars
    mode_x = 424
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(mode_x, top, "WORK-MODE MIX")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(mode_x, top - 13, "Derived from the raw location text; unknown stays visible.")
    modes = Counter(work_mode(row["location"]) for row in rows)
    mode_labels = [
        "Remote / flexible",
        "Hybrid",
        "On-site",
        "Location listed",
        "Not recorded",
    ]
    for index, label in enumerate(mode_labels):
        y = top - 42 - index * 25
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(mode_x, y + 2, label)
        canvas.setFillColor(HexColor("#DDD8CC"))
        canvas.roundRect(mode_x + 96, y, 170, 8, 4, fill=1, stroke=0)
        canvas.setFillColor(SAND if label != "Not recorded" else FAINT)
        canvas.roundRect(
            mode_x + 96,
            y,
            max(2, 170 * modes[label] / len(rows)),
            8,
            4,
            fill=1,
            stroke=0,
        )
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawRightString(mode_x + 288, y + 2, str(modes[label]))

    # Cadence
    cadence_y = 87
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(MARGIN, cadence_y + 127, "APPLICATION CADENCE")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(MARGIN, cadence_y + 114, "Verified submissions by day, plus the cumulative total.")
    daily = Counter(row["date"] for row in rows)
    pairs = sorted(
        daily.items(),
        key=lambda item: tuple(int(part) for part in item[0].split("/")),
    )
    chart_x = MARGIN
    chart_w = PAGE_W - (2 * MARGIN)
    chart_h = 82
    max_day = max(daily.values())
    col_gap = 5
    col_w = (chart_w - (len(pairs) - 1) * col_gap) / len(pairs)
    cumulative = 0
    points = []
    for index, (date, count) in enumerate(pairs):
        x = chart_x + index * (col_w + col_gap)
        height = chart_h * count / max_day
        canvas.setFillColor(SAND_PALE)
        canvas.roundRect(x, cadence_y, col_w, chart_h, 2, fill=1, stroke=0)
        canvas.setFillColor(SAND)
        canvas.roundRect(x, cadence_y, col_w, height, 2, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 6.5)
        canvas.drawCentredString(x + col_w / 2, cadence_y + height + 5, str(count))
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 6.5)
        canvas.drawCentredString(x + col_w / 2, cadence_y - 10, date)
        cumulative += count
        points.append(
            (
                x + col_w / 2,
                cadence_y + chart_h * cumulative / len(rows),
            )
        )
    canvas.setStrokeColor(INK)
    canvas.setLineWidth(1.2)
    for first, second in zip(points, points[1:]):
        canvas.line(first[0], first[1], second[0], second[1])
    for x, y in points:
        canvas.setFillColor(INK)
        canvas.circle(x, y, 2.2, fill=1, stroke=0)

    footer(canvas, page_number, ledger)


def draw_salary_page(canvas, ledger, rows, page_number, page_index, page_count):
    page_background(canvas)
    title_block(
        canvas,
        f"Salary map · {page_index + 1} of {page_count}",
        "Listed base salary ranges",
        "Sorted by midpoint. Equity and bonus remain unvalued; missing and nonnumeric compensation is not plotted.",
    )
    bands = [(row, parse_salary(row["salary"])) for row in rows]
    bands = [(row, band) for row, band in bands if band]
    domain_min = math.floor(min(band["min"] for _, band in bands) / 25000) * 25000
    domain_max = math.ceil(max(band["max"] for _, band in bands) / 25000) * 25000
    plot_x = 318
    plot_w = PAGE_W - MARGIN - plot_x
    top = PAGE_H - 116
    row_h = 22

    # Axis
    canvas.setStrokeColor(LINE)
    for index in range(6):
        x = plot_x + plot_w * index / 5
        canvas.line(x, top + 11, x, 55)
        value = domain_min + (domain_max - domain_min) * index / 5
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 6)
        canvas.drawCentredString(x, top + 17, money(value))

    for index, (row, band) in enumerate(bands):
        y = top - index * row_h
        if y < 53:
            break
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7.2)
        canvas.drawString(MARGIN, y, fit_text(row["company"], 98, "Helvetica-Bold", 7.2))
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 6.2)
        canvas.drawString(135, y, fit_text(row["role"], 168, "Helvetica", 6.2))
        left = plot_x + plot_w * (band["min"] - domain_min) / (domain_max - domain_min)
        right = plot_x + plot_w * (band["max"] - domain_min) / (domain_max - domain_min)
        canvas.setStrokeColor(SAND)
        canvas.setLineWidth(3)
        canvas.line(left, y + 1, max(left + 1, right), y + 1)
        mid = (left + right) / 2
        canvas.setFillColor(SAND)
        canvas.circle(mid, y + 1, 3.2, fill=1, stroke=0)
        if band["kind"] == "floor":
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawString(right + 3, y - 1, ">")
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica", 6.4)
        canvas.drawRightString(PAGE_W - MARGIN, y, fit_text(row["salary"], 97, size=6.4))
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.35)
        canvas.line(MARGIN, y - 8, PAGE_W - MARGIN, y - 8)

    footer(canvas, page_number, ledger)


def draw_ledger_page(canvas, ledger, rows, page_number, page_index, page_count):
    page_background(canvas)
    title_block(
        canvas,
        f"Verified ledger · {page_index + 1} of {page_count}",
        "Every application",
        "Current row state, original compensation text, work location, and submission date.",
    )
    columns = [
        ("COMPANY / ROLE", MARGIN, 225),
        ("COMPENSATION", 260, 140),
        ("LOCATION", 410, 175),
        ("STATUS", 595, 100),
        ("SENT", 705, 50),
    ]
    header_y = PAGE_H - 112
    canvas.setFillColor(INK)
    canvas.roundRect(MARGIN, header_y - 4, PAGE_W - (2 * MARGIN), 20, 4, fill=1, stroke=0)
    canvas.setFillColor(PAPER)
    canvas.setFont("Helvetica-Bold", 6.3)
    for label, x, _ in columns:
        canvas.drawString(x + 5, header_y + 3, label)

    status_colors = {
        "conversation": GREEN,
        "confirmed": BLUE,
        "submitted": AMBER,
        "rejected": RED,
    }
    row_h = 30
    top = header_y - 23
    for index, row in enumerate(rows):
        y = top - index * row_h
        if index % 2:
            canvas.setFillColor(WHITE)
            canvas.rect(MARGIN, y - 8, PAGE_W - (2 * MARGIN), row_h, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawString(MARGIN + 5, y + 8, fit_text(row["company"], 102, "Helvetica-Bold", 7))
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 6.3)
        canvas.drawString(MARGIN + 5, y - 2, fit_text(row["role"], 215, size=6.3))
        canvas.setFillColor(INK)
        canvas.drawString(265, y + 3, fit_text("Not posted" if row["salary"] == "—" else row["salary"], 130, size=6.3))
        canvas.drawString(415, y + 3, fit_text("Not recorded" if row["location"] == "—" else row["location"], 165, size=6.3))
        key = status_key(row["status"])
        canvas.setFillColor(status_colors[key])
        canvas.roundRect(600, y - 1, 5, 5, 1.5, fill=1, stroke=0)
        canvas.setFillColor(INK)
        canvas.drawString(610, y + 1, fit_text(row["status"], 80, size=6.3))
        canvas.drawString(710, y + 1, row["date"])
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.35)
        canvas.line(MARGIN, y - 8, PAGE_W - MARGIN, y - 8)

    footer(canvas, page_number, ledger)


def build():
    ledger = load_ledger()
    rows = flatten(ledger)
    salary_rows = sorted(
        [row for row in rows if parse_salary(row["salary"])],
        key=lambda row: parse_salary(row["salary"])["mid"],
        reverse=True,
    )
    salary_chunks = [salary_rows[index:index + 20] for index in range(0, len(salary_rows), 20)]
    ledger_chunks = [rows[index:index + 14] for index in range(0, len(rows), 14)]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(OUTPUT), pagesize=landscape(letter))
    canvas.setTitle("Career Canon — Michael Kushman")
    canvas.setAuthor("Michael Kushman")
    page = 1
    draw_overview(canvas, ledger, rows, page)
    canvas.showPage()
    page += 1
    for index, chunk in enumerate(salary_chunks):
        draw_salary_page(canvas, ledger, chunk, page, index, len(salary_chunks))
        canvas.showPage()
        page += 1
    for index, chunk in enumerate(ledger_chunks):
        draw_ledger_page(canvas, ledger, chunk, page, index, len(ledger_chunks))
        if index != len(ledger_chunks) - 1:
            canvas.showPage()
        page += 1
    canvas.save()
    print(f"Wrote {OUTPUT} with {page - 1} pages and {len(rows)} ledger rows.")


if __name__ == "__main__":
    build()
