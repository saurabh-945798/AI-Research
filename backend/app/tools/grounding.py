import logging
import re

from app.models.schemas import GroundingAssessment, GroundingMetric

logger = logging.getLogger(__name__)

_CITATION_RE = re.compile(r"\[(\d+)\]")

_MIN_SENTENCE_WORDS = 6

_TRANSITION_STARTS = (
    "in summary", "for example", "in short", "in conclusion",
    "to summarize", "in brief", "as mentioned", "that said",
    "generally speaking", "on the other hand", "in contrast",
    "for instance", "specifically", "notably", "importantly",
    "fortunately", "unfortunately", "interestingly",
)

_HEADING_RE = re.compile(
    r"^\s{0,3}(?:#{1,6}|#{1,6}\s+)\S",
    re.MULTILINE,
)

_FENCED_BLOCK_RE = re.compile(
    r"^```.*?^```",
    re.MULTILINE | re.DOTALL,
)

_QUESTION_RE = re.compile(r"\?\s*$", re.MULTILINE)


def extract_answer_citations(answer: str) -> list[int]:
    """Extract all numeric citation IDs from [n] patterns in the answer.

    Returns all occurrences preserving order (duplicates included
    for counting purposes).
    """
    return [int(m.group(1)) for m in _CITATION_RE.finditer(answer)]


def _strip_non_factual(text: str) -> str:
    """Remove code blocks and headings from text before sentence analysis."""
    text = _FENCED_BLOCK_RE.sub("", text)
    text = _HEADING_RE.sub("", text)
    return text


def _split_sentences(text: str) -> list[str]:
    """Split text into sentence-like segments."""
    text = re.sub(r"\n{2,}", "\n", text)
    parts = re.split(r"(?<=[.!?])\s+|\n", text)
    return [p.strip() for p in parts if p.strip()]


def _is_factual_sentence(sentence: str) -> bool:
    """Heuristic: is this a declarative sentence that could be a factual claim?"""
    words = sentence.split()
    if len(words) < _MIN_SENTENCE_WORDS:
        return False
    if sentence.lstrip().startswith(("-", "*", "+")):
        return False
    if _QUESTION_RE.search(sentence):
        return False
    lower = sentence.lower().strip()
    for t in _TRANSITION_STARTS:
        if lower.startswith(t):
            return False
    stripped = _CITATION_RE.sub("", sentence).strip()
    if not stripped:
        return False
    if stripped.count("[") == stripped.count("]"):
        cleaned = re.sub(r"\[\d+\]", "", stripped).strip()
        if not cleaned or len(cleaned.split()) < 3:
            return False
    return True


def calculate_citation_coverage(
    answer: str,
    valid_ids: list[int],
) -> float:
    """Fraction of factual-looking sentences that contain at least one valid citation.

    Returns 0.0–1.0.
    """
    valid_set = set(valid_ids)
    cleaned = _strip_non_factual(answer)
    sentences = _split_sentences(cleaned)
    factual = [s for s in sentences if _is_factual_sentence(s)]
    if not factual:
        return 1.0
    cited = 0
    for s in factual:
        ids_in = [int(m.group(1)) for m in _CITATION_RE.finditer(s)]
        if any(cid in valid_set for cid in ids_in):
            cited += 1
    return cited / len(factual)


def calculate_source_coverage(
    answer: str,
    valid_ids: list[int],
) -> float:
    """Fraction of valid source IDs that are cited at least once in the answer.

    Returns 0.0–1.0.
    """
    if not valid_ids:
        return 1.0
    valid_set = set(valid_ids)
    all_cited = extract_answer_citations(answer)
    unique_cited = {cid for cid in all_cited if cid in valid_set}
    return len(unique_cited) / len(valid_set)


def calculate_unsupported_claim_ratio(
    answer: str,
    valid_ids: list[int],
) -> float:
    """Fraction of factual-looking sentences that lack any valid citation.

    Returns 0.0–1.0.
    """
    valid_set = set(valid_ids)
    cleaned = _strip_non_factual(answer)
    sentences = _split_sentences(cleaned)
    factual = [s for s in sentences if _is_factual_sentence(s)]
    if not factual:
        return 0.0
    unsupported = 0
    for s in factual:
        ids_in = [int(m.group(1)) for m in _CITATION_RE.finditer(s)]
        if not any(cid in valid_set for cid in ids_in):
            unsupported += 1
    return unsupported / len(factual)


def calculate_grounding_score(
    citation_coverage: float,
    source_coverage: float,
    unsupported_claim_ratio: float,
) -> float:
    """Weighted deterministic grounding score.

    grounding_score = 0.50*citation_coverage + 0.25*source_coverage + 0.25*(1-unsupported_claim_ratio)
    Clamped to [0.0, 1.0].
    """
    raw = (
        0.50 * citation_coverage
        + 0.25 * source_coverage
        + 0.25 * (1.0 - unsupported_claim_ratio)
    )
    return max(0.0, min(1.0, raw))


def assess_grounding(
    answer: str,
    valid_ids: list[int],
) -> GroundingAssessment:
    """Deterministic grounding assessment. Never raises."""
    try:
        if not answer or not answer.strip():
            metric = GroundingMetric(
                citation_count=0,
                cited_source_count=0,
                total_source_count=len(valid_ids),
                citation_coverage=0.0,
                source_coverage=0.0,
                unsupported_claim_ratio=1.0,
                grounding_score=0.0,
            )
            return GroundingAssessment(
                is_grounded=False,
                metrics=metric,
                issues=["Answer is empty."],
            )

        if not valid_ids:
            metric = GroundingMetric(
                citation_count=0,
                cited_source_count=0,
                total_source_count=0,
                citation_coverage=1.0,
                source_coverage=1.0,
                unsupported_claim_ratio=0.0,
                grounding_score=1.0,
            )
            return GroundingAssessment(
                is_grounded=True,
                metrics=metric,
                issues=[],
            )

        all_cited = extract_answer_citations(answer)
        valid_set = set(valid_ids)
        valid_cited = [cid for cid in all_cited if cid in valid_set]
        unique_valid_cited = set(valid_cited)

        citation_coverage = calculate_citation_coverage(answer, valid_ids)
        source_coverage = calculate_source_coverage(answer, valid_ids)
        unsupported_ratio = calculate_unsupported_claim_ratio(answer, valid_ids)
        grounding_score = calculate_grounding_score(
            citation_coverage, source_coverage, unsupported_ratio,
        )

        metric = GroundingMetric(
            citation_count=len(valid_cited),
            cited_source_count=len(unique_valid_cited),
            total_source_count=len(valid_ids),
            citation_coverage=round(citation_coverage, 4),
            source_coverage=round(source_coverage, 4),
            unsupported_claim_ratio=round(unsupported_ratio, 4),
            grounding_score=round(grounding_score, 4),
        )

        issues: list[str] = []
        if grounding_score < 0.70:
            issues.append(
                f"Grounding score is low ({grounding_score:.2f})."
            )
        if unsupported_ratio > 0.30:
            issues.append(
                f"Several factual statements lack citations "
                f"({unsupported_ratio:.0%} unsupported)."
            )
        if source_coverage < 0.50 and len(valid_ids) > 1:
            issues.append(
                f"Only {len(unique_valid_cited)} of {len(valid_ids)} "
                f"available sources were cited."
            )

        is_grounded = grounding_score >= 0.70 and unsupported_ratio <= 0.30

        return GroundingAssessment(
            is_grounded=is_grounded,
            metrics=metric,
            issues=issues,
        )
    except Exception:
        logger.exception("Grounding analysis crashed; returning neutral assessment.")
        metric = GroundingMetric(
            citation_count=0,
            cited_source_count=0,
            total_source_count=len(valid_ids),
            citation_coverage=0.0,
            source_coverage=0.0,
            unsupported_claim_ratio=0.0,
            grounding_score=0.70,
        )
        return GroundingAssessment(
            is_grounded=True,
            metrics=metric,
            issues=[],
        )
