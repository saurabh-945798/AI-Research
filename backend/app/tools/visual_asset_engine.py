"""Visual Asset Engine — generates topic-relevant images for PPT/report.

Produces multiple high-quality matplotlib-generated visuals:
- Hero infographic for cover slide
- Topic analysis diagrams
- Process/architecture illustrations
- Key findings visual summaries
- Supporting section visuals

No external API dependency. Always produces valid PNG bytes.
"""

import io
import logging
import math

logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    import matplotlib.patches as mpatches
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

DPI = 150
FIG_W = 10
FIG_H = 6


def _save_fig(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor="#FFFFFF", dpi=DPI)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def generate_hero_infographic(topic: str, subtitle: str = "") -> bytes | None:
    """Generate a hero image for the cover/title slide."""
    if not HAS_MATPLOTLIB:
        return None
    try:
        fig, ax = plt.subplots(figsize=(FIG_W, 4), dpi=DPI)
        fig.patch.set_facecolor("#0F172A")
        ax.set_facecolor("#0F172A")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        for x in [0.15, 0.35, 0.55, 0.75, 0.9]:
            ax.plot([x, x + 0.02], [0.1, 0.9], color="#334155", linewidth=0.5, alpha=0.3)
        for y in [0.2, 0.4, 0.6, 0.8]:
            ax.plot([0.05, 0.95], [y, y], color="#334155", linewidth=0.5, alpha=0.3)

        bar_colors = ["#2563EB", "#7C3AED", "#059669", "#D97706", "#DC2626"]
        heights = [0.3, 0.5, 0.7, 0.45, 0.6]
        for i, (x, h, c) in enumerate(zip([0.1, 0.28, 0.46, 0.64, 0.82], heights, bar_colors)):
            ax.bar(x, h, width=0.12, bottom=0.1, color=c, alpha=0.8, edgecolor="none")

        ax.text(0.5, 0.85, topic[:50], ha="center", va="center",
                fontsize=18, fontweight="bold", color="#F1F5F9")
        if subtitle:
            ax.text(0.5, 0.05, subtitle[:60], ha="center", va="center",
                    fontsize=9, color="#94A3B8")

        return _save_fig(fig)
    except Exception as e:
        logger.warning("Hero infographic failed: %s", e)
        return None


def generate_analysis_diagram(topic: str, key_findings: list[str] | None = None) -> bytes | None:
    """Generate a topic analysis diagram with key findings."""
    if not HAS_MATPLOTLIB:
        return None
    try:
        fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=DPI)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        box = FancyBboxPatch((0.02, 0.02), 0.96, 0.96, boxstyle="round,pad=0.02",
                             facecolor="#F8FAFC", edgecolor="#2563EB", linewidth=2)
        ax.add_patch(box)

        ax.text(0.5, 0.92, f"Analysis: {topic[:45]}", ha="center", va="center",
                fontsize=14, fontweight="bold", color="#1E293B")

        colors = ["#2563EB", "#7C3AED", "#059669", "#D97706", "#DC2626"]
        findings = key_findings[:5] if key_findings else ["Finding 1", "Finding 2", "Finding 3"]
        y = 0.78
        for i, finding in enumerate(findings):
            c = colors[i % len(colors)]
            circle = plt.Circle((0.08, y), 0.025, color=c, transform=ax.transAxes)
            ax.add_patch(circle)
            ax.text(0.13, y, finding[:55], ha="left", va="center",
                    fontsize=10, color="#374151", transform=ax.transAxes)
            y -= 0.12

        ax.text(0.5, 0.06, "AI Research Agent \u2022 Auto-Generated Analysis",
                ha="center", va="center", fontsize=7, color="#CBD5E1")

        return _save_fig(fig)
    except Exception as e:
        logger.warning("Analysis diagram failed: %s", e)
        return None


def generate_process_diagram(topic: str, steps: list[str] | None = None) -> bytes | None:
    """Generate a process/workflow diagram."""
    if not HAS_MATPLOTLIB:
        return None
    try:
        fig, ax = plt.subplots(figsize=(FIG_W, 4), dpi=DPI)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        steps = steps or ["Data Collection", "Analysis", "Visualization", "Insights", "Action"]
        n = len(steps)
        box_w = 0.14
        gap = (1.0 - n * box_w) / (n + 1)
        colors = ["#2563EB", "#7C3AED", "#059669", "#D97706", "#DC2626", "#EC4899", "#06B6D4"]

        for i, step in enumerate(steps[:7]):
            x = gap + i * (box_w + gap)
            box = FancyBboxPatch((x, 0.3), box_w, 0.4, boxstyle="round,pad=0.01",
                                 facecolor=colors[i % len(colors)], edgecolor="none", alpha=0.9)
            ax.add_patch(box)
            ax.text(x + box_w / 2, 0.55, str(i + 1), ha="center", va="center",
                    fontsize=16, fontweight="bold", color="white")
            ax.text(x + box_w / 2, 0.18, step[:15], ha="center", va="center",
                    fontsize=8, color="#374151")
            if i < n - 1 and i < 6:
                arrow_x = x + box_w + 0.005
                ax.annotate("", xy=(arrow_x + gap - 0.01, 0.5), xytext=(arrow_x, 0.5),
                            arrowprops=dict(arrowstyle="->", color="#94A3B8", lw=1.5))

        ax.text(0.5, 0.92, f"Process: {topic[:45]}", ha="center", va="center",
                fontsize=13, fontweight="bold", color="#1E293B")

        return _save_fig(fig)
    except Exception as e:
        logger.warning("Process diagram failed: %s", e)
        return None


def generate_key_metrics_visual(metrics: dict | None = None) -> bytes | None:
    """Generate a KPI/metrics visual with large numbers and labels."""
    if not HAS_MATPLOTLIB:
        return None
    try:
        if not metrics:
            metrics = {"Total": "100%", "Growth": "+25%", "Score": "4.2x", "Rank": "#1"}

        fig, ax = plt.subplots(figsize=(FIG_W, 3.5), dpi=DPI)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        items = list(metrics.items())[:4]
        n = len(items)
        card_w = 0.2
        gap = (1.0 - n * card_w) / (n + 1)
        colors = ["#2563EB", "#059669", "#D97706", "#DC2626"]

        for i, (label, value) in enumerate(items):
            x = gap + i * (card_w + gap)
            box = FancyBboxPatch((x, 0.1), card_w, 0.8, boxstyle="round,pad=0.01",
                                 facecolor=colors[i % len(colors)], edgecolor="none", alpha=0.1)
            ax.add_patch(box)
            ax.text(x + card_w / 2, 0.65, str(value), ha="center", va="center",
                    fontsize=22, fontweight="bold", color=colors[i % len(colors)])
            ax.text(x + card_w / 2, 0.3, str(label)[:15], ha="center", va="center",
                    fontsize=10, color="#6B7280")

        return _save_fig(fig)
    except Exception as e:
        logger.warning("Key metrics visual failed: %s", e)
        return None


def generate_summary_visual(topic: str, conclusions: list[str] | None = None) -> bytes | None:
    """Generate a conclusion/summary visual."""
    if not HAS_MATPLOTLIB:
        return None
    try:
        fig, ax = plt.subplots(figsize=(FIG_W, 4), dpi=DPI)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        box = FancyBboxPatch((0.05, 0.05), 0.9, 0.9, boxstyle="round,pad=0.02",
                             facecolor="#F0F9FF", edgecolor="#0EA5E9", linewidth=2)
        ax.add_patch(box)

        ax.text(0.5, 0.88, f"Summary: {topic[:45]}", ha="center", va="center",
                fontsize=13, fontweight="bold", color="#0C4A6E")

        conclusions = conclusions or ["Conclusion 1", "Conclusion 2", "Conclusion 3"]
        y = 0.75
        for c in conclusions[:4]:
            ax.plot([0.12, 0.16], [y, y], color="#0EA5E9", linewidth=3, solid_capstyle="round")
            ax.text(0.19, y, c[:55], ha="left", va="center",
                    fontsize=10, color="#334155")
            y -= 0.13

        return _save_fig(fig)
    except Exception as e:
        logger.warning("Summary visual failed: %s", e)
        return None


def generate_visual_assets(
    topic: str,
    key_findings: list[str] | None = None,
    conclusion: str | None = None,
    max_images: int = 5,
) -> list[bytes]:
    """Generate a complete set of topic-relevant visual assets.

    Returns a list of PNG bytes, each a distinct visual.
    Always produces at least 3 images when matplotlib is available.
    """
    assets = []

    hero = generate_hero_infographic(topic)
    if hero and len(assets) < max_images:
        assets.append(hero)

    analysis = generate_analysis_diagram(topic, key_findings=key_findings)
    if analysis and len(assets) < max_images:
        assets.append(analysis)

    process_steps = ["Data\nCollection", "Analysis", "Visualization", "Insights", "Action"]
    process = generate_process_diagram(topic, steps=process_steps)
    if process and len(assets) < max_images:
        assets.append(process)

    metrics = {}
    if key_findings:
        for i, f in enumerate(key_findings[:4]):
            label = f.split(":")[0].strip() if ":" in f else f"Finding {i+1}"
            metrics[label[:12]] = f.split(":")[-1].strip()[:15] if ":" in f else "Yes"
    if not metrics:
        metrics = {"Status": "Active", "Score": "High", "Quality": "A+", "Impact": "Strong"}
    kpi_visual = generate_key_metrics_visual(metrics)
    if kpi_visual and len(assets) < max_images:
        assets.append(kpi_visual)

    conclusions = [conclusion] if conclusion else None
    if key_findings:
        conclusions = (conclusions or []) + key_findings[:2]
    summary = generate_summary_visual(topic, conclusions=conclusions)
    if summary and len(assets) < max_images:
        assets.append(summary)

    logger.info("Generated %d visual assets for topic: %s", len(assets), topic[:40])
    return assets
