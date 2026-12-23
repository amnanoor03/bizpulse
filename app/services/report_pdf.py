"""Draws the PDF business report (SRS FR-8). It only draws what it is given."""
import io
from dataclasses import dataclass
from datetime import date
from xml.sax.saxutils import escape

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = "#0F766E"
BLUE = "#0F766E"
ORANGE = "#F59E0B"
GREY = "#64748B"
LIGHT = "#F0FDFA"
BORDER = "#5EEAD4"
CHART_SIZE = (8, 3.4)  # inches; shown 16.5 cm wide


@dataclass
class ReportData:
    business_name: str
    generated_on: date
    kpis: dict  # the result of DashboardService.calculate_kpis (with data)
    charts: dict  # needs "monthly_revenue" and "product_performance" (DashboardService.chart_data)
    insight: str | None
    forecast: dict | None  # the same shape as the GET /forecast answer, or None


def pkr(value: float) -> str:
    return "PKR " + f"{round(value):,}"


def _pct(value) -> str:
    return "n/a" if value is None else f"{value}%"


def _short_money(value, _position=None) -> str:
    return f"{value / 1e6:.1f}M" if abs(value) >= 1e6 else f"{value / 1e3:.0f}k"


# ---------- charts (Figure objects, no pyplot, so two reports can run at the same time) ----------

def _new_axes():
    fig = Figure(figsize=CHART_SIZE, layout="constrained")
    ax = fig.add_subplot()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def _png(fig) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    buf.seek(0)
    return buf


def trend_chart(monthly: list[dict]) -> io.BytesIO:
    fig, ax = _new_axes()
    months = [m["month"] for m in monthly]
    positions = list(range(len(months)))
    ax.plot(positions, [m["revenue"] for m in monthly], color=BLUE, marker="o", linewidth=1.6)
    step = max(1, len(months) // 8)
    ax.set_xticks(positions[::step])
    ax.set_xticklabels(months[::step])
    ax.tick_params(axis="x", labelrotation=30)
    ax.yaxis.set_major_formatter(FuncFormatter(_short_money))
    ax.set_ylabel("PKR per month")
    ax.set_ylim(bottom=0)
    return _png(fig)


def product_chart(products: list[dict]) -> io.BytesIO:
    fig, ax = _new_axes()
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    top = products[:8][::-1]  # best product at the top
    ax.barh([p["product"] for p in top], [p["revenue"] for p in top], color=NAVY)
    ax.xaxis.set_major_formatter(FuncFormatter(_short_money))
    ax.set_xlabel("Revenue (PKR)")
    return _png(fig)


def forecast_chart(forecast: dict) -> io.BytesIO:
    fig, ax = _new_axes()
    h_dates = [date.fromisoformat(p["date"]) for p in forecast["history"]]
    h_values = [p["revenue"] for p in forecast["history"]]
    f_dates = [date.fromisoformat(p["date"]) for p in forecast["forecast"]]
    predicted = [p["predicted"] for p in forecast["forecast"]]
    lower = [p["lower"] for p in forecast["forecast"]]
    upper = [p["upper"] for p in forecast["forecast"]]

    ax.fill_between(f_dates, lower, upper, color=ORANGE, alpha=0.18, label="Likely range")
    ax.plot(h_dates, h_values, color=BLUE, linewidth=1.3, label="History")
    ax.plot(
        [h_dates[-1]] + f_dates,
        [h_values[-1]] + predicted,
        color=ORANGE,
        linestyle="--",
        linewidth=1.6,
        label="Forecast",
    )
    ax.yaxis.set_major_formatter(FuncFormatter(_short_money))
    ax.set_ylabel("PKR per day")
    ax.set_ylim(bottom=0)
    ax.tick_params(axis="x", labelrotation=30)
    ax.legend(loc="lower left", fontsize=8, frameon=False, ncol=3)
    return _png(fig)


# ---------- the document ----------

def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], textColor=colors.HexColor(NAVY),
                                fontSize=24, alignment=0, spaceAfter=4),
        "subtitle": ParagraphStyle("st", parent=base["BodyText"], fontSize=17, leading=22,
                                   textColor=colors.HexColor(NAVY), spaceBefore=4),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], textColor=colors.HexColor(NAVY),
                             spaceBefore=14, spaceAfter=6),
        "body": ParagraphStyle("b", parent=base["BodyText"], fontSize=10.5, leading=15),
        "small": ParagraphStyle("s", parent=base["BodyText"], fontSize=8.5, leading=11,
                                textColor=colors.HexColor(GREY)),
        "label": ParagraphStyle("l", parent=base["BodyText"], fontSize=9, leading=11,
                                textColor=colors.HexColor(GREY)),
        "value": ParagraphStyle("v", parent=base["BodyText"], fontSize=13, leading=17,
                                textColor=colors.HexColor(NAVY), fontName="Helvetica-Bold"),
    }


def _decorate(canvas, doc) -> None:
    """Branding on every page: a navy bar at the top and a footer (SRS FR-8, BR-1)."""
    width, height = A4
    canvas.saveState()
    canvas.setFillColor(colors.HexColor(NAVY))
    canvas.rect(0, height - 1.1 * cm, width, 1.1 * cm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 11)
    canvas.drawString(2 * cm, height - 0.75 * cm, "BizPulse")
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(width - 2 * cm, height - 0.75 * cm, "AI-Powered Business Intelligence")
    canvas.setFillColor(colors.HexColor(GREY))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(2 * cm, 1.1 * cm, "BizPulse business report")
    canvas.drawRightString(width - 2 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def _box_style(rows: int, cols: int) -> TableStyle:
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LIGHT)),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor(BORDER)),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor(BORDER)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ])


def _image(buf: io.BytesIO) -> Image:
    return Image(buf, width=16.5 * cm, height=7.0 * cm)


def build_pdf(target, data: ReportData, compress: bool = True) -> None:
    """Write the report to `target` (a file path). compress=False is used by the tests."""
    s = _styles()
    k = data.kpis
    story = []

    story.append(Paragraph("Business report", s["title"]))
    story.append(Spacer(1, 6))
    story.append(Paragraph(escape(data.business_name), s["subtitle"]))
    story.append(Paragraph(f"Generated on {data.generated_on:%d %B %Y} (UTC)", s["small"]))
    story.append(Spacer(1, 10))

    # Key figures
    growth = k.get("growth_rate")
    growth_text = "Not enough data" if growth is None else f"{'+' if growth > 0 else ''}{growth}%"
    top = k["top_product"]
    best_text = escape(f"{top['name']} ({top['units_sold']:,} units)")

    def cell(label: str, value: str):
        return [Paragraph(label, s["label"]), Paragraph(value, s["value"])]

    kpi_table = Table(
        [
            [cell("Total revenue", pkr(k["total_revenue"])), cell("Best product", best_text)],
            [cell("Monthly growth", growth_text), cell("Average order value", pkr(k["avg_order_value"]))],
        ],
        colWidths=[8.25 * cm, 8.25 * cm],
    )
    kpi_table.setStyle(_box_style(2, 2))
    story.append(Paragraph("Key figures", s["h2"]))
    story.append(kpi_table)

    # Insight
    story.append(Paragraph("Business insight", s["h2"]))
    if data.insight:
        story.append(Paragraph(escape(data.insight), s["body"]))
        story.append(Paragraph("Written automatically from your sales figures.", s["small"]))
    else:
        story.append(Paragraph("No insight is available yet.", s["body"]))

    # Charts
    story.append(KeepTogether([
        Paragraph("Monthly revenue trend", s["h2"]),
        _image(trend_chart(data.charts["monthly_revenue"])),
    ]))
    story.append(KeepTogether([
        Paragraph("Product performance", s["h2"]),
        _image(product_chart(data.charts["product_performance"])),
    ]))

    # Forecast
    f = data.forecast
    story.append(Paragraph("Sales forecast: next 30 days", s["h2"]))
    if f is None:
        story.append(Paragraph(
            "No forecast yet. A forecast needs at least 30 days of sales history, "
            "with sales on at least 20 of those days.", s["body"]))
    else:
        peak_day = date.fromisoformat(f["peak_day"]["date"])
        facts = Table(
            [
                [Paragraph("Model used", s["label"]), Paragraph(escape(f["model"]), s["body"])],
                [Paragraph("Backtest accuracy", s["label"]),
                 Paragraph(f"{_pct(f['accuracy'])} (simple baseline: {_pct(f['baseline_accuracy'])})", s["body"])],
                [Paragraph("Expected revenue, next 30 days", s["label"]),
                 Paragraph(pkr(f["forecast_total"]), s["body"])],
                [Paragraph("Peak day", s["label"]),
                 Paragraph(f"{peak_day:%A %d %B} ({pkr(f['peak_day']['revenue'])})", s["body"])],
            ],
            colWidths=[6.5 * cm, 10 * cm],
        )
        facts.setStyle(_box_style(4, 2))
        story.append(facts)
        story.append(Spacer(1, 8))
        story.append(_image(forecast_chart(f)))
        story.append(Paragraph(
            "Accuracy is 100 minus the average error (WMAPE), measured by hiding past days and "
            "forecasting them. The shaded band is where most past days landed "
            "(10th to 90th percentile of the past errors). A forecast is a guide, not a promise.",
            s["small"]))

    doc = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="BizPulse business report",
        author="BizPulse",
        pageCompression=1 if compress else 0,
    )
    doc.build(story, onFirstPage=_decorate, onLaterPages=_decorate)