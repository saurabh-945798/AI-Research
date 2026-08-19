import logging
import re

logger = logging.getLogger(__name__)

_CITATION_RE = re.compile(r"\[(\d+)\]")


def build_citation_map(normalized_sources: list[dict]) -> dict[int, dict[str, str]]:
    """Build a deterministic citation ID mapping from normalized deduplicated sources.

    Returns:
        {1: {"title": "...", "url": "..."}, 2: {...}, ...}
    """
    citation_map: dict[int, dict[str, str]] = {}
    for idx, source in enumerate(normalized_sources, start=1):
        citation_map[idx] = {
            "title": source.get("title", ""),
            "url": source.get("url", ""),
        }
    return citation_map


def citation_map_to_text(citation_map: dict[int, dict[str, str]]) -> str:
    """Format citation map into a human-readable string for the synthesis prompt."""
    if not citation_map:
        return ""
    lines = []
    for cid in sorted(citation_map):
        entry = citation_map[cid]
        lines.append(f"[{cid}] Title: {entry['title']}, URL: {entry['url']}")
    return "\n".join(lines)


def validate_citations(answer: str, valid_ids: set[int]) -> str:
    """Strip invalid citation IDs from the answer.

    Valid IDs are those present in valid_ids (built from normalized sources).
    Invalid citation references (e.g. [99], [0]) are removed from the text.
    Valid citations are preserved unchanged.
    """
    if not valid_ids:
        has_citations = _CITATION_RE.search(answer)
        if has_citations:
            cleaned = _CITATION_RE.sub("", answer)
            logger.warning(
                "Answer contained citations but no valid sources exist; "
                "all citations removed."
            )
            return _collapse_whitespace(cleaned)
        return answer

    invalid_found: list[str] = []

    def _replacer(match: re.Match) -> str:
        num = int(match.group(1))
        if num in valid_ids:
            return match.group(0)
        invalid_found.append(match.group(0))
        return ""

    cleaned = _CITATION_RE.sub(_replacer, answer)

    if invalid_found:
        logger.warning(
            "Removed invalid citation IDs from answer: %s", ", ".join(invalid_found)
        )

    return _collapse_whitespace(cleaned)


def _collapse_whitespace(text: str) -> str:
    """Clean up stray whitespace left by citation removal."""
    text = re.sub(r"  +", " ", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    text = re.sub(r"\(\s*\)", "", text)
    return text.strip()
