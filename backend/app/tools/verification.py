import logging
import re

logger = logging.getLogger(__name__)

_RAW_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_CITATION_RE = re.compile(r"\[(\d+)\]")


def find_citation_ids(answer: str) -> list[int]:
    """Extract unique numeric citation IDs from [n] patterns.

    Preserves first-seen order.
    """
    seen: set[int] = set()
    result: list[int] = []
    for match in _CITATION_RE.finditer(answer):
        cid = int(match.group(1))
        if cid not in seen:
            seen.add(cid)
            result.append(cid)
    return result


def find_invalid_citations(
    answer: str,
    valid_ids: set[int],
) -> list[int]:
    """Return citation IDs used in the answer that are not in valid_ids."""
    all_ids = find_citation_ids(answer)
    return [cid for cid in all_ids if cid not in valid_ids]


def has_raw_urls(answer: str) -> bool:
    """Detect raw HTTP/HTTPS URLs in the answer text."""
    return bool(_RAW_URL_RE.search(answer))


def validate_answer_quality(
    answer: str,
    valid_ids: set[int],
) -> dict:
    """Lightweight local quality check on a synthesized answer.

    Returns a dict with:
      valid: bool
      citation_ids: list[int]
      invalid_citation_ids: list[int]
      has_raw_urls: bool
      reasons: list[str]

    Must never raise.
    """
    try:
        if not answer or not answer.strip():
            return {
                "valid": False,
                "citation_ids": [],
                "invalid_citation_ids": [],
                "has_raw_urls": False,
                "reasons": ["Answer is empty."],
            }

        citation_ids = find_citation_ids(answer)
        invalid_ids = find_invalid_citations(answer, valid_ids)
        raw_urls = has_raw_urls(answer)

        reasons: list[str] = []
        if invalid_ids:
            reasons.append(
                f"Invalid citation IDs found: {invalid_ids}"
            )
        if raw_urls:
            reasons.append("Answer contains raw URLs.")

        return {
            "valid": len(reasons) == 0,
            "citation_ids": citation_ids,
            "invalid_citation_ids": invalid_ids,
            "has_raw_urls": raw_urls,
            "reasons": reasons,
        }
    except Exception:
        logger.exception("Local quality validation crashed; treating as suspicious.")
        return {
            "valid": False,
            "citation_ids": [],
            "invalid_citation_ids": [],
            "has_raw_urls": False,
            "reasons": ["Local validation encountered an unexpected error."],
        }
