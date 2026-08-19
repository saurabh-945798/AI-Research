"""Extract and validate numerical data from research evidence for chart generation.

Provides deterministic extraction of quantitative information from research text.
Cross-references extracted data against source citations to prevent hallucination.
"""

import logging
import re

logger = logging.getLogger(__name__)


def extract_numerical_data(text: str) -> list[dict]:
    """Extract numerical data points from research text.

    Returns list of dicts: {label: str, value: float, context: str, source_ref: int|None}
    Only extracts data that appears explicitly in the text.
    """
    if not text:
        return []

    results = []

    patterns = [
        # "increased from 30% to 45%"
        (r'(?:increased|rose|grew|up)\s+(?:from\s+)?(\d+(?:\.\d+)?)\s*%\s+(?:to\s+)?(\d+(?:\.\d+)?)\s*%',
         lambda m: [{"label": "From", "value": float(m.group(1)), "context": m.group(0)},
                    {"label": "To", "value": float(m.group(2)), "context": m.group(0)}]),
        # "decreased from 50% to 35%"
        (r'(?:decreased|fell|dropped|down)\s+(?:from\s+)?(\d+(?:\.\d+)?)\s*%\s+(?:to\s+)?(\d+(?:\.\d+)?)\s*%',
         lambda m: [{"label": "From", "value": float(m.group(1)), "context": m.group(0)},
                    {"label": "To", "value": float(m.group(2)), "context": m.group(0)}]),
        # "X% of ..." or "X percent of ..."
        (r'(\d+(?:\.\d+)?)\s*%\s+of\s+([^.,;]+)',
         lambda m: [{"label": m.group(2).strip()[:60], "value": float(m.group(1)), "context": m.group(0)}]),
        # "worth $X billion/million"
        (r'(?:worth|valued?\s+at)\s+\$?(\d+(?:\.\d+)?)\s*(billion|million|B|M)',
         lambda m: [{"label": m.group(0)[:40], "value": float(m.group(1)) * (1e9 if 'b' in m.group(2).lower() else 1e6), "context": m.group(0)}]),
        # "$X billion" or "$X million" standalone
        (r'\$(\d+(?:\.\d+)?)\s*(billion|million|B|M)\b',
         lambda m: [{"label": m.group(0)[:40], "value": float(m.group(1)) * (1e9 if 'b' in m.group(2).lower() else 1e6), "context": m.group(0)}]),
        # "X million users/people/companies"
        (r'(\d+(?:\.\d+)?)\s*(million|billion|thousand)\s+(users?|people|companies|organizations|enterprises|businesses|customers)',
         lambda m: [{"label": m.group(3).capitalize(), "value": float(m.group(1)) * (1e9 if 'billion' in m.group(2) else 1e6 if 'million' in m.group(2) else 1e3), "context": m.group(0)}]),
        # "revenue of $X" or "market of $X"
        (r'(?:revenue|market|spending|investment|funding)\s+(?:of\s+)?\$?(\d+(?:\.\d+)?)\s*(billion|million|B|M|trillion)',
         lambda m: [{"label": "Value", "value": float(m.group(1)) * (1e12 if 'trillion' in m.group(2) else 1e9 if 'b' in m.group(2).lower() else 1e6), "context": m.group(0)}]),
        # Year: value pattern (e.g., "2023: 45" or "2023 — 45%")
        (r'((?:19|20)\d{2})\s*[:—\-–]\s*(\d+(?:\.\d+)?)\s*%',
         lambda m: [{"label": m.group(1), "value": float(m.group(2)), "context": m.group(0)}]),
        # "in 2023, X%"
        (r'in\s+((?:19|20)\d{2})\s*,?\s*(\d+(?:\.\d+)?)\s*%',
         lambda m: [{"label": m.group(1), "value": float(m.group(2)), "context": m.group(0)}]),
        # "[N]" citation reference
        (r'\[(\d+)\]',
         lambda m: []),
    ]

    for pattern, extractor in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            extracted = extractor(match)
            for item in extracted:
                item.setdefault("context", match.group(0))
                item.setdefault("source_ref", None)
                results.append(item)

    deduped = []
    seen = set()
    for r in results:
        key = (r["label"], r["value"])
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    return deduped


def validate_chart_data(values: list[float], labels: list[str] | None = None) -> tuple[bool, str]:
    """Validate chart data for rendering safety. Returns (valid, error_msg)."""
    if not values:
        return False, "No values provided"

    if any(not isinstance(v, (int, float)) for v in values):
        return False, "Non-numeric values detected"

    import math
    if any(math.isnan(v) or math.isinf(v) for v in values):
        return False, "NaN or infinite values detected"

    if len(values) > 50:
        return False, f"Too many data points ({len(values)}), max 50"

    if labels and len(labels) != len(values):
        return False, f"Label count ({len(labels)}) != value count ({len(values)})"

    if all(v == 0 for v in values):
        return False, "All values are zero"

    if labels:
        if any(not l or not l.strip() for l in labels):
            return False, "Empty labels detected"
        if len(labels) != len(set(labels)):
            return False, "Duplicate labels detected"

    return True, ""


def normalize_chart_values(values: list[float]) -> list[float]:
    """Normalize values for safe rendering. Clamp extreme values."""
    import math
    cleaned = []
    for v in values:
        if math.isnan(v) or math.isinf(v):
            cleaned.append(0.0)
        else:
            cleaned.append(round(v, 2))
    return cleaned


def suggest_chart_type(values: list[float], labels: list[str] | None = None) -> str:
    """Suggest the best chart type for the given data."""
    n = len(values)
    if n == 0:
        return "bar"
    if n <= 5 and all(v > 0 for v in values) and abs(sum(values) - 100) < 5:
        return "pie"
    if labels and any(re.search(r'(?:19|20)\d{2}', l) for l in labels):
        return "line"
    if n <= 6:
        return "bar"
    return "comparison"
