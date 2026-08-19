import logging
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

logger = logging.getLogger(__name__)

_TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
}


def normalize_url(raw_url: str) -> str | None:
    """Normalize a URL for comparison: strip trailing slashes and tracking params."""
    if not raw_url or not raw_url.strip():
        return None

    url = raw_url.strip()

    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None

    # Remove tracking query parameters
    if parsed.query:
        params = parse_qs(parsed.query, keep_blank_values=True)
        cleaned = {
            k: v for k, v in params.items()
            if k.lower() not in _TRACKING_PARAMS
        }
        new_query = urlencode(cleaned, doseq=True) if cleaned else ""
    else:
        new_query = ""

    # Rebuild: strip trailing slash from path, remove empty query
    path = parsed.path.rstrip("/") or "/"
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc,
        path,
        parsed.params,
        new_query,
        "",  # drop fragment
    ))
    return normalized


def _is_valid_result(item: dict) -> bool:
    """Check if a raw Tavily result has usable fields."""
    url = item.get("url")
    if not url or not isinstance(url, str) or not url.strip():
        return False
    normalized = normalize_url(url)
    return normalized is not None


def normalize_results(raw_results: list[dict]) -> list[dict]:
    """Clean, normalize, and deduplicate Tavily search results.

    Preserves original ordering. Skips unusable entries.
    Returns a list of dicts with keys: title, url, content.
    """
    seen_urls: set[str] = set()
    normalized: list[dict] = []

    for item in raw_results:
        try:
            if not isinstance(item, dict):
                continue

            if not _is_valid_result(item):
                logger.debug("Skipping result with missing/malformed URL: %s", item.get("url"))
                continue

            url = normalize_url(item["url"])
            if url in seen_urls:
                logger.debug("Skipping duplicate URL: %s", url)
                continue

            title = item.get("title") or ""
            content = item.get("content") or ""

            seen_urls.add(url)
            normalized.append({
                "title": title.strip(),
                "url": url,
                "content": content.strip(),
            })
        except Exception:
            logger.warning("Skipping malformed Tavily result: %s", item, exc_info=True)
            continue

    return normalized
