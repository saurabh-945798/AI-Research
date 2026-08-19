"""Comprehensive auto-chart generator for Insights & Analytics.

Extracts ALL numerical data from research text — using flexible, permissive
regex patterns designed for LLM-generated report text — and generates 3-8+
diverse, analytically meaningful charts.
"""

import re
import math
import logging
from app.models.schemas import ChartSpec, ImageSpec

logger = logging.getLogger(__name__)


# ── Helpers ──────────────────────────────────────────────────────────────────

_UNIT_MULT = {
    "trillion": 1e12, "billion": 1e9, "million": 1e6, "thousand": 1e3,
    "hundred": 1e2, "t": 1e12, "b": 1e9, "m": 1e6, "k": 1e3,
}


def _deduplicate(data: list[dict], key: str = "label") -> list[dict]:
    seen = set()
    result = []
    for item in data:
        k = item.get(key, "")
        if k not in seen:
            seen.add(k)
            result.append(item)
    return result


def _clean_label(text: str, max_len: int = 30) -> str:
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:max_len].rstrip(" ,;:")


# ── Flexible Data Extraction ─────────────────────────────────────────────────

def _extract_all_numerical_data(text: str) -> dict:
    """Extract numerical data using many flexible patterns.

    Designed for LLM-generated report text which may use varied formats:
    - "45% of enterprises"  /  "45 percent"  /  "45.2%"
    - "$196.63 billion"  /  "196.63 billion dollars"  /  "196.63B"
    - "2023 was 196.63 billion"  /  "In 2023: $196B"
    - "grew from 35% to 72%"  /  "increased from 50 to 100"
    - "3.8 million professionals"  /  "150 enterprises"
    """
    data = {
        "percentages": [],
        "currency": [],
        "year_values": [],
        "before_after": [],
        "counts": [],
        "plain_numbers": [],
    }

    # ── Percentages ──────────────────────────────────────────────────────
    # "45% market share" / "45.2% of enterprises" / "grew 42%"
    pct_patterns = [
        r'(\d+(?:\.\d+)?)\s*%\s*(?:of\s+)?([^.,;:\n]{3,60})',
        r'(\d+(?:\.\d+)?)\s*percent(?:\s+of)?\s+([^.,;:\n]{3,60})',
        r'([a-zA-Z][^.,;:\n]{3,40}?)\s*(?:at|of|was|is|reached|representing)\s*(\d+(?:\.\d+)?)\s*%',
    ]
    for pat in pct_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            groups = m.groups()
            if m.lastindex == 2 and groups[0][0].isalpha():
                label = _clean_label(groups[0])
                val = float(groups[1])
            elif m.lastindex == 2:
                label = _clean_label(groups[1])
                val = float(groups[0])
            else:
                label = _clean_label(groups[1])
                val = float(groups[0])
            if val > 0:
                data["percentages"].append({"label": label, "value": val})

    # ── Currency ─────────────────────────────────────────────────────────
    # "$196.63 billion" / "$5.8M" / "196.63 billion dollars" / "196.63B"
    currency_patterns = [
        r'\$\s*(\d+(?:\.\d+)?)\s*(trillion|billion|million|thousand|T|B|M|K)\b',
        r'(\d+(?:\.\d+)?)\s*(trillion|billion|million|thousand)\s*dollars?\b',
        r'(\d+(?:\.\d+)?)\s*(T|B|M|K)\b',
        r'(\$[\d,.]+\s*(?:trillion|billion|million|thousand|T|B|M|K))\b',
    ]
    for pat in currency_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            if m.lastindex == 1 and m.group(1).startswith('$'):
                label = _clean_label(m.group(1))
                numeric = re.sub(r'[^\d.]', '', m.group(1))
                val = float(numeric) if numeric else 0
            else:
                val = float(m.group(1))
                unit = m.group(2).lower()
                val *= _UNIT_MULT.get(unit, 1)
                label = f"${m.group(1)} {m.group(2)}"
            if val > 0:
                data["currency"].append({"label": label, "value": val})

    # ── Year-Value Pairs ─────────────────────────────────────────────────
    # "2023 was 196.63" / "In 2023: $196B" / "2021 (42%)" / "2021: 42%"
    # "grew from 2021 to 2025" / "2021-2025: growth"
    year_patterns = [
        r'((?:19|20)\d{2})\s*[:\-=]\s*\$?\s*(\d+(?:\.\d+)?)\s*(%|trillion|billion|million|T|B|M|K)?\b',
        r'((?:19|20)\d{2})\s*\(\s*(\d+(?:\.\d+)?)\s*%\s*\)',
        r'((?:19|20)\d{2})[^.\n]{0,20}?(\d+(?:\.\d+)?)\s*%',
        r'((?:19|20)\d{2})[^.\n]{0,20}?(\d+(?:\.\d+)?)\s*(trillion|billion|million)',
        r'((?:19|20)\d{2})\s*[-–]\s*((?:19|20)\d{2})[^.\n]{0,40}?(\d+(?:\.\d+)?)\s*%',
        r'((?:19|20)\d{2})\s*(?:reached|hit|grew|was|stood at)\s*\$?\s*(\d+(?:\.\d+)?)\s*(%|trillion|billion|million|T|B|M|K)?',
    ]
    for pat in year_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            groups = m.groups()
            year = groups[0]
            val = float(groups[1])
            unit = (groups[2] or "").lower() if len(groups) > 2 else ""
            if unit == "%":
                pass
            elif unit in _UNIT_MULT:
                val *= _UNIT_MULT[unit]
            if val > 0:
                data["year_values"].append({"label": year, "value": val})

    # ── Before/After (growth/decline) ────────────────────────────────────
    ba_patterns = [
        r'(?:increased|grew|rose|from)\s+(?:from\s+)?(\d+(?:\.\d+)?)\s*%?\s*(?:to\s+)?(\d+(?:\.\d+)?)\s*%?',
        r'(?:decreased|fell|dropped|down|declined)\s+(?:from\s+)?(\d+(?:\.\d+)?)\s*%?\s*(?:to\s+)?(\d+(?:\.\d+)?)\s*%?',
        r'(?:from\s+)?(\d+(?:\.\d+)?)\s*(?:to|[-–])\s*(\d+(?:\.\d+)?)\s*%',
        r'(?:increased|grew|rose|jumped|climbed)\s+(?:from\s+)?(\d+(?:\.\d+)?)\s*(?:to\s+|[-–]\s*)(\d+(?:\.\d+)?)',
    ]
    for pat in ba_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            fr, to = float(m.group(1)), float(m.group(2))
            if fr != to:
                data["before_after"].append({"from": fr, "to": to, "context": m.group(0)[:60]})

    # ── Counts (N million/billion people/companies/etc) ───────────────────
    count_patterns = [
        r'(\d+(?:\.\d+)?)\s*(million|billion|thousand|hundred|trillion)\s+(users?|people|companies|organizations?|enterprises?|businesses?|customers?|employees?|professionals?|devices?|installations?|firms?|organizations?)',
        r'(\d+(?:\.\d+)?)\s*(million|billion|thousand)\s+',
    ]
    for pat in count_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            val = float(m.group(1))
            unit = m.group(2).lower()
            label_part = m.group(3) if m.lastindex >= 3 and m.group(3) else "units"
            label = f"{m.group(1)} {m.group(2)} {label_part}"
            data["counts"].append({"label": _clean_label(label), "value": val * _UNIT_MULT.get(unit, 1)})

    # ── Plain numbers with context (fallback) ────────────────────────────
    # "at 3.8 million" / "reached 196.63 billion" / "grew to 350"
    plain_patterns = [
        r'(?:reached|hit|grew to|stood at|totaled?|amounted? to)\s*\$?\s*(\d+(?:\.\d+)?)\s*(trillion|billion|million|thousand|T|B|M|K)?\b',
        r'(?:average|total|revenue|market cap|spending|investment|funding|ROI|CAGR)\s*(?:of|:)?\s*\$?\s*(\d+(?:\.\d+)?)\s*(trillion|billion|million|thousand|T|B|M|K|%)?\b',
        r'(\d+(?:\.\d+)?)\s*(trillion|billion|million)\s+(?:dollars?|USD)',
    ]
    for pat in plain_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            val = float(m.group(1))
            unit = (m.group(2) or "").lower() if m.lastindex >= 2 else ""
            if unit in _UNIT_MULT:
                val *= _UNIT_MULT[unit]
            label = _clean_label(m.group(0)[:40])
            if val > 0:
                data["plain_numbers"].append({"label": label, "value": val})

    # Deduplicate each category
    for key in data:
        data[key] = _deduplicate(data[key])

    logger.info("Extracted: %d%%, %d currency, %d year, %d B/A, %d counts, %d plain",
                len(data["percentages"]), len(data["currency"]),
                len(data["year_values"]), len(data["before_after"]),
                len(data["counts"]), len(data["plain_numbers"]))
    return data


# ── Chart Generation ────────────────────────────────────────────────────────

def auto_generate_charts(report_text: str, topic: str = "", max_charts: int = 8) -> list[ChartSpec]:
    """Generate diverse, analytically meaningful charts from research text.

    Strategy: generate charts from whatever data IS available.
    Minimum 3 charts whenever ANY numerical data exists.
    """
    combined = f"{report_text or ''}"
    data = _extract_all_numerical_data(combined)
    charts = []

    # Gather all available data pools
    year_data = sorted(_deduplicate(data["year_values"], "label"), key=lambda x: x["label"])
    currency_data = _deduplicate(data["currency"], "label")
    pct_data = _deduplicate(data["percentages"], "label")
    ba_data = data["before_after"]
    count_data = _deduplicate(data["counts"], "label")
    plain_data = _deduplicate(data["plain_numbers"], "label")

    # ── Chart 1: Trend (line) — if year data exists ──────────────────────
    if len(year_data) >= 2 and len(charts) < max_charts:
        items = year_data[:8]
        charts.append(ChartSpec(
            chart_type="line",
            title="Trend Over Time",
            x_labels=[d["label"] for d in items],
            values=[d["value"] for d in items],
            y_axis_label="Value",
            explanation="Temporal trend extracted from research data",
        ))

    # ── Chart 2: Financial / Currency overview (bar) ─────────────────────
    if len(currency_data) >= 2 and len(charts) < max_charts:
        items = currency_data[:6]
        charts.append(ChartSpec(
            chart_type="bar",
            title="Financial Overview",
            x_labels=[d["label"][:20] for d in items],
            values=[d["value"] for d in items],
            y_axis_label="Value",
            explanation="Financial figures extracted from research",
        ))

    # ── Chart 3: Distribution (pie) — if percentage data exists ──────────
    if len(pct_data) >= 2 and len(charts) < max_charts:
        items = sorted(pct_data, key=lambda x: x["value"], reverse=True)[:6]
        # Only use positive values for pie
        items = [i for i in items if i["value"] > 0]
        if len(items) >= 2:
            charts.append(ChartSpec(
                chart_type="pie",
                title="Distribution Analysis",
                x_labels=[d["label"][:25] for d in items],
                values=[d["value"] for d in items],
                explanation="Percentage distribution of key metrics",
            ))

    # ── Chart 4: Ranking (comparison) — if multiple items exist ──────────
    all_rankable = pct_data + currency_data
    if len(all_rankable) >= 3 and len(charts) < max_charts:
        ranked = sorted(all_rankable, key=lambda x: x["value"], reverse=True)[:6]
        charts.append(ChartSpec(
            chart_type="comparison",
            title="Ranking Analysis",
            x_labels=[d["label"][:25] for d in ranked],
            values=[d["value"] for d in ranked],
            explanation="Ranked comparison of key metrics",
        ))

    # ── Chart 5: Growth (before/after bar) ───────────────────────────────
    if ba_data and len(charts) < max_charts:
        items = ba_data[:4]
        from_vals = [d["from"] for d in items]
        to_vals = [d["to"] for d in items]
        labels = [f"Item {i+1}" for i in range(len(items))]
        charts.append(ChartSpec(
            chart_type="bar",
            title="Growth Analysis (Before vs After)",
            x_labels=labels + [f"{l} (After)" for l in labels],
            values=from_vals + to_vals,
            series=[from_vals, to_vals],
            y_axis_label="Value",
            explanation="Before/after comparison showing growth patterns",
        ))

    # ── Chart 6: Scale / Volume (comparison) ─────────────────────────────
    if len(count_data) >= 2 and len(charts) < max_charts:
        items = count_data[:6]
        charts.append(ChartSpec(
            chart_type="comparison",
            title="Scale & Volume",
            x_labels=[d["label"][:25] for d in items],
            values=[d["value"] for d in items],
            explanation="Volume and scale comparison across categories",
        ))

    # ── Chart 7: Combined view (bar) — if we have mixed data ─────────────
    if pct_data and currency_data and len(charts) < max_charts:
        min_len = min(len(pct_data), len(currency_data))
        if min_len >= 2:
            combined_labels = [pct_data[i]["label"][:20] for i in range(min_len)]
            combined_values = [pct_data[i]["value"] for i in range(min_len)]
            charts.append(ChartSpec(
                chart_type="bar",
                title="Adoption vs Investment",
                x_labels=combined_labels,
                values=combined_values,
                y_axis_label="Value",
                explanation="Relationship between adoption rates and investment levels",
            ))

    # ── Chart 8: Plain numbers overview (bar) — fallback ─────────────────
    if plain_data and len(charts) < max_charts:
        items = plain_data[:6]
        charts.append(ChartSpec(
            chart_type="bar",
            title="Key Metrics Overview",
            x_labels=[d["label"][:20] for d in items],
            values=[d["value"] for d in items],
            y_axis_label="Value",
            explanation="Overview of key extracted metrics",
        ))

    # ── Absolute fallback: if NO charts at all, create from ANY data ─────
    if not charts:
        all_data = pct_data + currency_data + count_data + plain_data
        if all_data:
            items = sorted(all_data, key=lambda x: x["value"], reverse=True)[:5]
            charts.append(ChartSpec(
                chart_type="bar",
                title="Key Metrics Summary",
                x_labels=[d["label"][:20] for d in items],
                values=[d["value"] for d in items],
                explanation="Summary of key extracted metrics",
            ))
        else:
            # Last resort: extract ANY numbers from text
            nums = re.findall(r'(\d+(?:\.\d+)?)', combined)
            if len(nums) >= 3:
                values = [float(n) for n in nums[:5]]
                charts.append(ChartSpec(
                    chart_type="bar",
                    title="Numerical Data Points",
                    x_labels=[f"Metric {i+1}" for i in range(len(values))],
                    values=values,
                    explanation="Extracted numerical data points from the report",
                ))

    logger.info("Auto-generated %d diverse charts from text", len(charts))
    return charts


# ── KPI & Insights ──────────────────────────────────────────────────────────

def generate_kpi_summary(charts: list[ChartSpec]) -> dict:
    """Generate KPI summary from chart data."""
    all_values = []
    all_labels = []
    for c in charts:
        all_values.extend(c.values)
        all_labels.extend(c.x_labels[:len(c.values)])

    if not all_values:
        return {}

    positive_vals = [v for v in all_values if v > 0]
    if not positive_vals:
        return {}
    return {
        "total": sum(positive_vals),
        "average": sum(positive_vals) / len(positive_vals),
        "highest": max(positive_vals),
        "lowest": min(positive_vals),
        "count": len(positive_vals),
        "highest_label": all_labels[all_values.index(max(positive_vals))],
        "lowest_label": all_labels[all_values.index(min(positive_vals))],
    }


def generate_text_insights(charts: list[ChartSpec], topic: str = "") -> list[str]:
    """Generate data-driven text insights from chart data."""
    insights = []
    kpis = generate_kpi_summary(charts)
    if not kpis:
        return ["Insufficient data for automated insights."]

    if kpis.get("highest_label"):
        insights.append(f"Highest value: {kpis['highest_label']} at {kpis['highest']:,.2f}")
    if kpis.get("lowest_label"):
        insights.append(f"Lowest value: {kpis['lowest_label']} at {kpis['lowest']:,.2f}")
    if kpis.get("average"):
        insights.append(f"Average across all metrics: {kpis['average']:,.2f}")

    for chart in charts:
        if chart.chart_type == "line" and len(chart.values) >= 2:
            first, last = chart.values[0], chart.values[-1]
            if first > 0:
                growth = ((last - first) / first) * 100
                direction = "increased" if growth > 0 else "declined"
                insights.append(f"Overall trend: {direction} by {abs(growth):.1f}% from {chart.x_labels[0]} to {chart.x_labels[-1]}")

        if chart.chart_type == "pie" and chart.values:
            total = sum(chart.values)
            if total > 0:
                max_idx = chart.values.index(max(chart.values))
                share = (chart.values[max_idx] / total) * 100
                insights.append(f"Largest share: {chart.x_labels[max_idx]} ({share:.1f}%)")

        if chart.chart_type == "bar" and len(chart.values) >= 2:
            sorted_vals = sorted(zip(chart.x_labels, chart.values), key=lambda x: x[1], reverse=True)
            if sorted_vals[0][1] > 0:
                ratio = sorted_vals[0][1] / max(sorted_vals[-1][1], 0.01)
                insights.append(f"Top performer ({sorted_vals[0][0]}) is {ratio:.1f}x the lowest ({sorted_vals[-1][0]})")

    if topic:
        insights.insert(0, f"Analysis of {topic} reveals the following key patterns:")

    return insights[:8]


# ── Image Generation ────────────────────────────────────────────────────────

def auto_generate_images(report_text: str, topic: str, max_images: int = 2) -> list[ImageSpec]:
    images = []
    if topic and len(images) < max_images:
        images.append(ImageSpec(query=f"{topic} illustration", target_section="insights", caption=f"Visual for {topic}"))
    if topic and len(images) < max_images:
        images.append(ImageSpec(query=f"{topic} infographic diagram", target_section="analysis", caption=f"Diagram for {topic}"))
    return images


def generate_topic_infographic(topic: str, key_findings: list[str] | None = None, accent: str = "#2563EB") -> bytes | None:
    """Generate a styled infographic image for a topic. Returns PNG bytes."""
    try:
        import io
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyBboxPatch
    except ImportError:
        return None

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    box = FancyBboxPatch((0.03, 0.03), 0.94, 0.94, boxstyle="round,pad=0.02",
                         facecolor="#F8FAFC", edgecolor=accent, linewidth=2.5)
    ax.add_patch(box)

    title_text = topic[:55] if topic else "Research Insights"
    ax.text(0.5, 0.88, title_text, ha="center", va="center",
            fontsize=16, fontweight="bold", color="#1E293B", wrap=True)

    if key_findings:
        y = 0.76
        for finding in key_findings[:6]:
            ax.plot([0.08, 0.12], [y, y], color=accent, linewidth=3, solid_capstyle="round")
            ax.text(0.15, y, finding[:55], ha="left", va="center",
                    fontsize=9, color="#475569", wrap=True)
            y -= 0.10
    else:
        ax.text(0.5, 0.5, "[AI-Generated Research Summary]", ha="center", va="center",
                fontsize=12, color="#94A3B8")

    ax.text(0.5, 0.06, "AI Research Agent \u2022 Auto-Generated Visual",
            ha="center", va="center", fontsize=7, color="#CBD5E1")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    buf.seek(0)
    return buf.read()
