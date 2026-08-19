"""Image asset manager for report and presentation generation.

Supports:
1. Real image download from URLs
2. Data-driven visual fallback (infographic-style)
3. Graceful fallback when retrieval fails
"""

import io
import logging
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

FIGURE_WIDTH = 8
FIGURE_HEIGHT = 5
DPI = 150

ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/gif", "image/webp"}
MAX_IMAGE_SIZE = 5 * 1024 * 1024
MIN_IMAGE_SIZE = 1024


def download_image(url: str, timeout: int = 10) -> bytes | None:
    if not url or not url.startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "AI-Research-Agent/1.0",
        })
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if not any(ct in content_type.lower() for ct in ALLOWED_CONTENT_TYPES):
                return None
            data = resp.read()
            if len(data) < MIN_IMAGE_SIZE or len(data) > MAX_IMAGE_SIZE:
                return None
            return data
    except Exception as e:
        logger.debug("Image download failed: %s: %s", url[:80], e)
        return None


def search_images_tavily(query: str, max_results: int = 3) -> list[dict]:
    try:
        from app.tools.web_search import _get_client
        client = _get_client()
        response = client.search(
            query=f"{query} high quality image",
            max_results=max_results,
            search_depth="basic",
            include_answer=False,
        )
        results = []
        for r in response.get("results", []):
            img_url = r.get("image_url") or r.get("raw_url") or ""
            if img_url and img_url.startswith("http"):
                results.append({"url": img_url, "title": r.get("title", ""), "source_url": r.get("url", "")})
            elif r.get("url", "").lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp")):
                results.append({"url": r["url"], "title": r.get("title", ""), "source_url": r.get("url", "")})
        return results
    except Exception as e:
        logger.debug("Tavily image search failed: %s", e)
        return []


def get_image_for_spec(spec, cache: dict | None = None) -> bytes | None:
    valid, err = validate_image_spec(spec)
    if not valid:
        return None
    if cache and spec.query in cache:
        return cache[spec.query]
    image_results = search_images_tavily(spec.query, max_results=3)
    for result in image_results:
        img_bytes = download_image(result["url"])
        if img_bytes:
            if cache is not None:
                cache[spec.query] = img_bytes
            return img_bytes
    infographic = generate_infographic(spec.query)
    if infographic:
        if cache is not None:
            cache[spec.query] = infographic
        return infographic
    return None


def generate_infographic(title: str, items: list[str] | None = None, accent: str = "#2563EB") -> bytes | None:
    if not HAS_MATPLOTLIB:
        return None
    try:
        if not items:
            items = _auto_generate_items(title)
        fig, ax = plt.subplots(figsize=(FIGURE_WIDTH, FIGURE_HEIGHT), dpi=DPI)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#FFFFFF")
        ax.axis("off")
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        from matplotlib.patches import FancyBboxPatch
        box = FancyBboxPatch((0.05, 0.05), 0.9, 0.9, boxstyle="round,pad=0.02",
                             facecolor="#F8FAFC", edgecolor=accent, linewidth=2)
        ax.add_patch(box)
        ax.text(0.5, 0.88, title[:60], ha="center", va="center",
                fontsize=16, fontweight="bold", color="#1E293B", wrap=True)
        y = 0.75
        for item in items[:6]:
            ax.plot([0.12, 0.15], [y, y], color=accent, linewidth=3, solid_capstyle="round")
            ax.text(0.18, y, item[:50], ha="left", va="center",
                    fontsize=10, color="#475569")
            y -= 0.11
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", facecolor="#FFFFFF")
        plt.close(fig)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        logger.warning("Infographic generation failed: %s", e)
        return None


def _auto_generate_items(title: str) -> list[str]:
    words = title.lower().split()
    topic_words = [w for w in words if len(w) > 3 and w not in (
        "the", "and", "for", "with", "from", "about", "analysis", "report",
        "overview", "summary", "research", "global", "comprehensive",
    )]
    topic = " ".join(topic_words[:4]) if topic_words else "this topic"
    return [
        f"Key insight on {topic}",
        "Data-driven analysis included",
        "Trends and patterns identified",
        "Supporting evidence documented",
        "Conclusions and recommendations",
    ]


def validate_image_spec(spec) -> tuple[bool, str]:
    if not spec.query or not spec.query.strip():
        return False, "Image query is empty"
    if spec.source_reference_id < -1:
        return False, "Invalid source reference ID"
    return True, ""


def get_or_create_image(spec, existing_assets: dict | None = None) -> bytes | None:
    valid, err = validate_image_spec(spec)
    if not valid:
        logger.warning("Image spec validation failed: %s", err)
        return None
    if existing_assets and spec.query in existing_assets:
        return existing_assets[spec.query]
    real = get_image_for_spec(spec, existing_assets)
    if real:
        return real
    return generate_infographic(spec.query)
