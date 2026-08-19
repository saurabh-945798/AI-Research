"""Deterministic chart renderer using Matplotlib.

Charts are generated from ChartSpec data only.
No LLM calls. No network. No API keys.
"""

import io
import logging
import math

logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    logger.warning("matplotlib not installed — chart rendering disabled")

# ── Design constants ─────────────────────────────────────────────────────────

COLORS = ["#2563EB", "#DC2626", "#059669", "#D97706", "#7C3AED", "#EC4899", "#06B6D4"]
BG_COLOR = "#FFFFFF"
TEXT_COLOR = "#1F2937"
GRID_COLOR = "#E5E7EB"
ACCENT = "#2563EB"

FIGURE_WIDTH = 8
FIGURE_HEIGHT = 5
DPI = 150


def _validate_chart_spec(spec) -> tuple[bool, str]:
    """Validate a ChartSpec before rendering. Returns (valid, error_msg)."""
    if not HAS_MATPLOTLIB:
        return False, "matplotlib not installed"

    valid_types = {"bar", "line", "pie", "comparison", "forecast"}
    if spec.chart_type not in valid_types:
        return False, f"Unsupported chart type: {spec.chart_type}"

    if not spec.title or not spec.title.strip():
        return False, "Chart title is empty"

    if spec.chart_type in ("bar", "line", "comparison"):
        if not spec.values or len(spec.values) == 0:
            return False, "No values provided"
        if any(not isinstance(v, (int, float)) for v in spec.values):
            return False, "Non-numeric values detected"
        if any(math.isnan(v) or math.isinf(v) for v in spec.values):
            return False, "NaN or infinite values detected"
        if spec.x_labels and len(spec.x_labels) != len(spec.values):
            return False, f"Label count ({len(spec.x_labels)}) != value count ({len(spec.values)})"

    if spec.chart_type == "pie":
        if not spec.values or len(spec.values) == 0:
            return False, "No values for pie chart"
        if any(v < 0 for v in spec.values):
            return False, "Pie chart values must be non-negative"

    return True, ""


def render_bar_chart(spec) -> bytes | None:
    """Render a bar chart from a ChartSpec."""
    valid, err = _validate_chart_spec(spec)
    if not valid:
        logger.warning("Bar chart validation failed: %s", err)
        return None

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    labels = spec.x_labels or [f"Item {i+1}" for i in range(len(spec.values))]
    colors = COLORS[: len(spec.values)]

    bars = ax.bar(labels, spec.values, color=colors, edgecolor="white", linewidth=0.5)

    for bar, val in zip(bars, spec.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(spec.values) * 0.02,
            f"{val:,.0f}" if val == int(val) else f"{val:,.1f}",
            ha="center",
            va="bottom",
            fontsize=9,
            color=TEXT_COLOR,
        )

    ax.set_title(spec.title, fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)
    if spec.x_axis_label:
        ax.set_xlabel(spec.x_axis_label, fontsize=10, color=TEXT_COLOR)
    if spec.y_axis_label:
        ax.set_ylabel(spec.y_axis_label, fontsize=10, color=TEXT_COLOR)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.yaxis.grid(True, color=GRID_COLOR, linestyle="--", alpha=0.7)
    ax.tick_params(colors=TEXT_COLOR, labelsize=9)

    if spec.source_reference_ids:
        src_text = "Sources: " + ", ".join(f"[{i}]" for i in spec.source_reference_ids)
        fig.text(0.99, 0.01, src_text, ha="right", va="bottom", fontsize=7, color="#9CA3AF")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def render_line_chart(spec) -> bytes | None:
    """Render a line chart from a ChartSpec."""
    valid, err = _validate_chart_spec(spec)
    if not valid:
        logger.warning("Line chart validation failed: %s", err)
        return None

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    labels = spec.x_labels or [f"Point {i+1}" for i in range(len(spec.values))]

    ax.plot(labels, spec.values, color=ACCENT, linewidth=2.5, marker="o", markersize=6)
    ax.fill_between(range(len(spec.values)), spec.values, alpha=0.1, color=ACCENT)

    for i, val in enumerate(spec.values):
        ax.annotate(
            f"{val:,.0f}" if val == int(val) else f"{val:,.1f}",
            (i, val),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center",
            fontsize=8,
            color=TEXT_COLOR,
        )

    ax.set_title(spec.title, fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)
    if spec.x_axis_label:
        ax.set_xlabel(spec.x_axis_label, fontsize=10, color=TEXT_COLOR)
    if spec.y_axis_label:
        ax.set_ylabel(spec.y_axis_label, fontsize=10, color=TEXT_COLOR)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.yaxis.grid(True, color=GRID_COLOR, linestyle="--", alpha=0.7)
    ax.tick_params(colors=TEXT_COLOR, labelsize=9)

    if spec.source_reference_ids:
        src_text = "Sources: " + ", ".join(f"[{i}]" for i in spec.source_reference_ids)
        fig.text(0.99, 0.01, src_text, ha="right", va="bottom", fontsize=7, color="#9CA3AF")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def render_pie_chart(spec) -> bytes | None:
    """Render a pie chart from a ChartSpec."""
    valid, err = _validate_chart_spec(spec)
    if not valid:
        logger.warning("Pie chart validation failed: %s", err)
        return None

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
    fig.patch.set_facecolor(BG_COLOR)

    labels = spec.x_labels or [f"Slice {i+1}" for i in range(len(spec.values))]
    colors = COLORS[: len(spec.values)]

    wedges, texts, autotexts = ax.pie(
        spec.values,
        labels=labels,
        colors=colors,
        autopct="%1.1f%%",
        startangle=90,
        textprops={"fontsize": 9, "color": TEXT_COLOR},
    )
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("white")
        at.set_fontweight("bold")

    ax.set_title(spec.title, fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)

    if spec.source_reference_ids:
        src_text = "Sources: " + ", ".join(f"[{i}]" for i in spec.source_reference_ids)
        fig.text(0.99, 0.01, src_text, ha="right", va="bottom", fontsize=7, color="#9CA3AF")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def render_comparison_chart(spec) -> bytes | None:
    """Render a horizontal bar comparison chart."""
    valid, err = _validate_chart_spec(spec)
    if not valid:
        logger.warning("Comparison chart validation failed: %s", err)
        return None

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    labels = spec.x_labels or [f"Item {i+1}" for i in range(len(spec.values))]
    colors = COLORS[: len(spec.values)]

    y_pos = range(len(spec.values))
    bars = ax.barh(y_pos, spec.values, color=colors, edgecolor="white", linewidth=0.5, height=0.6)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9, color=TEXT_COLOR)

    for bar, val in zip(bars, spec.values):
        ax.text(
            bar.get_width() + max(spec.values) * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{val:,.0f}" if val == int(val) else f"{val:,.1f}",
            va="center",
            fontsize=9,
            color=TEXT_COLOR,
        )

    ax.set_title(spec.title, fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)
    if spec.x_axis_label:
        ax.set_xlabel(spec.x_axis_label, fontsize=10, color=TEXT_COLOR)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.xaxis.grid(True, color=GRID_COLOR, linestyle="--", alpha=0.7)
    ax.tick_params(colors=TEXT_COLOR, labelsize=9)

    if spec.source_reference_ids:
        src_text = "Sources: " + ", ".join(f"[{i}]" for i in spec.source_reference_ids)
        fig.text(0.99, 0.01, src_text, ha="right", va="bottom", fontsize=7, color="#9CA3AF")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def render_forecast_chart(spec) -> bytes | None:
    """Render a forecast line chart with historical vs forecast distinction."""
    if not spec.values or len(spec.values) == 0:
        return None
    if not HAS_MATPLOTLIB:
        return None

    fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
    fig.patch.set_facecolor(BG_COLOR)
    ax.set_facecolor(BG_COLOR)

    labels = spec.x_labels or [f"Point {i+1}" for i in range(len(spec.values))]
    values = spec.values
    n = len(values)

    split = len(spec.series[0]) if spec.series and spec.series[0] else n // 2
    split = max(1, min(split, n - 1))

    ax.plot(range(split), values[:split], color="#1F2937", linewidth=2.5, marker="o", markersize=5, label="Actual", zorder=5)
    ax.plot(range(split - 1, n), values[split - 1:], color="#2563EB", linewidth=2.5, linestyle="--", marker="s", markersize=5, label="Forecast", zorder=5)

    if len(spec.series) >= 3:
        lower = spec.series[1] if len(spec.series) > 1 else []
        upper = spec.series[2] if len(spec.series) > 2 else []
        if lower and upper and len(lower) == len(upper) == (n - split):
            ax.fill_between(range(split - 1, n), lower, upper, alpha=0.2, color="#2563EB", label="Confidence Range", zorder=3)

    for i, val in enumerate(values):
        offset_y = 8
        ax.annotate(
            f"{val:,.0f}" if val == int(val) else f"{val:,.1f}",
            (i, val), textcoords="offset points", xytext=(0, offset_y),
            ha="center", fontsize=7, color="#1F2937",
        )

    ax.axvline(x=split - 0.5, color="#9CA3AF", linestyle=":", alpha=0.7, zorder=4)

    ax.set_title(spec.title, fontsize=14, fontweight="bold", color=TEXT_COLOR, pad=15)
    if spec.x_axis_label:
        ax.set_xlabel(spec.x_axis_label, fontsize=10, color=TEXT_COLOR)
    if spec.y_axis_label:
        ax.set_ylabel(spec.y_axis_label, fontsize=10, color=TEXT_COLOR)
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.yaxis.grid(True, color=GRID_COLOR, linestyle="--", alpha=0.7)
    ax.tick_params(colors=TEXT_COLOR, labelsize=9)

    if spec.source_reference_ids:
        src_text = "Sources: " + ", ".join(f"[{i}]" for i in spec.source_reference_ids)
        fig.text(0.99, 0.01, src_text, ha="right", va="bottom", fontsize=7, color="#9CA3AF")

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


RENDERERS = {
    "bar": render_bar_chart,
    "line": render_line_chart,
    "pie": render_pie_chart,
    "comparison": render_comparison_chart,
    "forecast": render_forecast_chart,
}


def render_chart(spec) -> bytes | None:
    """Render a chart from a ChartSpec. Returns PNG bytes or None on failure."""
    renderer = RENDERERS.get(spec.chart_type)
    if not renderer:
        logger.warning("No renderer for chart type: %s", spec.chart_type)
        return None
    try:
        return renderer(spec)
    except Exception as e:
        logger.exception("Chart render failed (%s): %s", spec.chart_type, e)
        return None


def render_charts(chart_specs: list) -> dict[int, bytes]:
    """Render multiple charts. Returns {index: png_bytes} for successful renders."""
    results = {}
    for i, spec in enumerate(chart_specs):
        png = render_chart(spec)
        if png:
            results[i] = png
    return results
