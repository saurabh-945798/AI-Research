import logging
from datetime import date

from app.agent.prompts.research_prompt import (
    DECISION_SYSTEM_PROMPT,
    EVIDENCE_EXTRACTION_PROMPT,
    REFINEMENT_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    SYNTHESIS_NO_WEB_PROMPT,
    VERIFICATION_SYSTEM_PROMPT,
)
from app.models.schemas import (
    ConversationMessage, Evidence, GroundingAssessment, RefinementRequest,
    ResearchPlan, ResearchEvidence, ResearchVerification, ResearchConfidence,
    Source,
)
from app.services.llm import generate_structured_content, generate_content
from app.tools.citations import build_citation_map, citation_map_to_text, validate_citations
from app.tools.normalize import normalize_results
from app.tools.source_quality import score_sources, score_evidence_confidence, calculate_research_confidence
from app.tools.verification import validate_answer_quality
from app.tools.grounding import assess_grounding
from app.tools.conversation import format_conversation_history
from app.tools.web_search import search_web

logger = logging.getLogger(__name__)


class WebSearchError(Exception):
    """Raised when web search is required but fails or returns no results."""


def _decide(
    topic: str,
    conversation_history: list[ConversationMessage] | None = None,
) -> ResearchPlan:
    today = date.today()
    current_date_str = today.strftime("%B %d, %Y")
    current_year = today.year

    user_prompt = (
        f"Current date: {current_date_str} (year {current_year})\n\n"
        f"Analyze this question and create a research plan:\n\n{topic}"
    )

    if conversation_history:
        conv_text = format_conversation_history(conversation_history)
        user_prompt = f"{conv_text}\n\nCurrent request:\n{user_prompt}"

    result = generate_structured_content(
        system_instruction=DECISION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=ResearchPlan,
    )
    if result.needs_web_search and not result.search_query:
        logger.error(
            "ResearchPlan has needs_web_search=true but empty search_query; "
            "rejecting invalid plan."
        )
        raise ValueError(
            "Research planning failed: web search was required but "
            "no valid search query could be generated."
        )
    return result


def _search(query: str) -> list[dict]:
    return search_web(query, max_results=5)


def _extract_evidence(topic: str, normalized_sources: list[dict]) -> ResearchEvidence:
    sources_text = "\n\n".join(
        f"- URL: {r['url']}\n  Title: {r['title']}\n  Content: {r['content']}"
        for r in normalized_sources
    )
    user_prompt = (
        f"User question: {topic}\n\n"
        f"Available sources:\n\n{sources_text}\n\n"
        "Extract the most important factual claims and map each to its supporting source URL(s)."
    )
    return generate_structured_content(
        system_instruction=EVIDENCE_EXTRACTION_PROMPT,
        user_prompt=user_prompt,
        response_schema=ResearchEvidence,
    )


def _validate_evidence_urls(
    evidence: ResearchEvidence,
    valid_urls: set[str],
) -> ResearchEvidence:
    validated = []
    for item in evidence.evidence:
        filtered_urls = [u for u in item.source_urls if u in valid_urls]
        if not filtered_urls:
            logger.debug(
                "Discarding evidence item with no valid source URLs: %s",
                item.claim[:80],
            )
            continue
        validated.append(
            Evidence(
                claim=item.claim,
                source_urls=filtered_urls,
                evidence=item.evidence,
            )
        )
    return ResearchEvidence(evidence=validated)


def _format_confidence_context(confidence: ResearchConfidence) -> str:
    """Format research confidence into a short advisory section for the synthesis prompt."""
    lines = [
        f"Overall confidence: {confidence.overall_score:.2f}",
        f"Reason: {confidence.reason}",
    ]
    if confidence.source_quality:
        lines.append("Source quality:")
        for sq in confidence.source_quality:
            lines.append(f"  [{sq.source_id}] {sq.category} ({sq.score:.2f}): {sq.reason}")
    if confidence.evidence_confidence:
        lines.append("Evidence confidence:")
        for ec in confidence.evidence_confidence:
            lines.append(f"  - {ec.claim[:60]}... score={ec.score:.2f} ({ec.reason})")
    return "\n".join(lines)


def _synthesize(
    topic: str,
    normalized_sources: list[dict],
    evidence: ResearchEvidence,
    citation_map: dict[int, dict[str, str]],
    confidence: ResearchConfidence | None = None,
    conversation_history: list[ConversationMessage] | None = None,
) -> str:
    citation_text = citation_map_to_text(citation_map)
    sources_text = "\n\n".join(
        f"- URL: {r['url']}\n  Title: {r['title']}\n  Content: {r['content']}"
        for r in normalized_sources
    )
    evidence_text = "\n\n".join(
        f"- Claim: {e.claim}\n  Sources: {', '.join(e.source_urls)}\n  Evidence: {e.evidence}"
        for e in evidence.evidence
    )
    prompt_parts = [
        f"Original question: {topic}\n",
        f"Citation map:\n\n{citation_text}\n",
        f"Normalized sources:\n\n{sources_text}\n",
        f"Extracted evidence:\n\n{evidence_text}\n",
    ]
    if confidence is not None:
        confidence_text = _format_confidence_context(confidence)
        prompt_parts.append(f"Research confidence context (advisory only):\n\n{confidence_text}\n")
    if conversation_history:
        conv_text = format_conversation_history(conversation_history)
        prompt_parts.append(f"Previous conversation context:\n\n{conv_text}\n")
    prompt_parts.append(
        "Answer the original question. Use the evidence as your primary basis for factual claims. "
        "Use citation IDs from the citation map."
    )
    user_prompt = "\n".join(prompt_parts)
    return generate_content(SYNTHESIS_SYSTEM_PROMPT + "\n\n" + user_prompt)


def _verify_answer(
    answer: str,
    normalized_sources: list[dict],
    evidence: ResearchEvidence,
    citation_map: dict[int, dict[str, str]],
    grounding: GroundingAssessment | None = None,
) -> ResearchVerification:
    """LLM-based verification of the synthesized answer against evidence."""
    citation_text = citation_map_to_text(citation_map)
    sources_text = "\n\n".join(
        f"- URL: {r['url']}\n  Title: {r['title']}\n  Content: {r['content']}"
        for r in normalized_sources
    )
    evidence_text = "\n\n".join(
        f"- Claim: {e.claim}\n  Sources: {', '.join(e.source_urls)}\n  Evidence: {e.evidence}"
        for e in evidence.evidence
    )
    prompt_parts = [
        f"Generated answer:\n\n{answer}\n\n",
        f"Citation map:\n\n{citation_text}\n\n",
        f"Normalized sources:\n\n{sources_text}\n\n",
        f"Extracted evidence:\n\n{evidence_text}\n\n",
    ]
    if grounding is not None:
        g = grounding.metrics
        grounding_lines = [
            "Grounding assessment:",
            f"- grounding_score: {g.grounding_score:.2f}",
            f"- citation_coverage: {g.citation_coverage:.2f}",
            f"- source_coverage: {g.source_coverage:.2f}",
            f"- unsupported_claim_ratio: {g.unsupported_claim_ratio:.2f}",
        ]
        if grounding.issues:
            grounding_lines.append("- issues:")
            for issue in grounding.issues:
                grounding_lines.append(f"  - {issue}")
        prompt_parts.append("\n".join(grounding_lines) + "\n\n")
    prompt_parts.append(
        "Verify each factual claim in the answer against the provided evidence."
    )
    user_prompt = "".join(prompt_parts)
    return generate_structured_content(
        system_instruction=VERIFICATION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=ResearchVerification,
    )


def _refine_answer(
    topic: str,
    answer: str,
    normalized_sources: list[dict],
    evidence: ResearchEvidence,
    citation_map: dict[int, dict[str, str]],
    confidence: ResearchConfidence | None,
    verification: ResearchVerification,
    grounding: GroundingAssessment | None = None,
) -> str:
    """Perform exactly one refinement pass on an unsupported answer."""
    citation_text = citation_map_to_text(citation_map)
    sources_text = "\n\n".join(
        f"- URL: {r['url']}\n  Title: {r['title']}\n  Content: {r['content']}"
        for r in normalized_sources
    )
    evidence_text = "\n\n".join(
        f"- Claim: {e.claim}\n  Sources: {', '.join(e.source_urls)}\n  Evidence: {e.evidence}"
        for e in evidence.evidence
    )
    unsupported_claims = [
        f"- Claim: {c.claim} (reason: {c.reason})"
        for c in verification.claims
        if not c.supported
    ]
    unsupported_text = "\n".join(unsupported_claims) if unsupported_claims else "None identified."

    prompt_parts = [
        f"Original question: {topic}\n",
        f"Current answer (contains unsupported claims):\n\n{answer}\n",
        f"Unsupported claims identified by verification:\n\n{unsupported_text}\n",
        f"Citation map:\n\n{citation_text}\n",
        f"Normalized sources:\n\n{sources_text}\n",
        f"Extracted evidence:\n\n{evidence_text}\n",
    ]
    if grounding is not None:
        g = grounding.metrics
        grounding_lines = [
            "Grounding assessment:",
            f"- grounding_score: {g.grounding_score:.2f}",
            f"- citation_coverage: {g.citation_coverage:.2f}",
            f"- source_coverage: {g.source_coverage:.2f}",
            f"- unsupported_claim_ratio: {g.unsupported_claim_ratio:.2f}",
        ]
        if grounding.issues:
            grounding_lines.append("- issues:")
            for issue in grounding.issues:
                grounding_lines.append(f"  - {issue}")
        prompt_parts.append("\n".join(grounding_lines) + "\n\n")
    if confidence is not None:
        confidence_text = _format_confidence_context(confidence)
        prompt_parts.append(f"Research confidence context (advisory only):\n\n{confidence_text}\n")
    prompt_parts.append(
        "Refine the answer: improve source grounding, ensure every factual claim "
        "is supported by available evidence, remove unsupported claims, correct "
        "conflicting claims, and produce an accurate answer using only the "
        "provided evidence and valid citation IDs."
    )
    user_prompt = "".join(prompt_parts)

    result = generate_structured_content(
        system_instruction=REFINEMENT_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=RefinementRequest,
    )
    return result.refined_answer


def research_topic(
    topic: str,
    conversation_history: list[ConversationMessage] | None = None,
) -> tuple[str, bool, list[Source]]:
    plan = _decide(topic, conversation_history)
    logger.info(
        "Plan for '%s': needs_web_search=%s, freshness=%s, intent=%s, reason=%s",
        topic,
        plan.needs_web_search,
        plan.freshness_required,
        plan.research_intent,
        plan.reason,
    )

    if not plan.needs_web_search or not plan.search_query:
        no_web_prompt = f"Question: {topic}\n\nNo web search was performed. Answer from your general knowledge."
        if conversation_history:
            conv_text = format_conversation_history(conversation_history)
            no_web_prompt = f"{conv_text}\n\nCurrent request:\n{no_web_prompt}"
        answer = generate_content(
            SYNTHESIS_NO_WEB_PROMPT + "\n\n" + no_web_prompt
        )
        return answer, False, []

    try:
        raw_results = _search(plan.search_query)
    except Exception as e:
        logger.error("Web search failed for query '%s': %s", plan.search_query, e)
        raise WebSearchError(
            "Web search was required but could not be completed. "
            "The information service is currently unavailable."
        ) from e

    search_results = normalize_results(raw_results)

    if not search_results:
        logger.warning("No usable results after normalization for query '%s'", plan.search_query)
        raise WebSearchError(
            "Web search was required but returned no relevant results "
            "for the given query."
        )

    valid_urls = {r["url"] for r in search_results}

    try:
        raw_evidence = _extract_evidence(topic, search_results)
    except Exception as e:
        logger.exception("Evidence extraction failed: %s: %s", type(e).__name__, e)
        raise RuntimeError(
            "Research pipeline failed during evidence extraction."
        ) from e

    evidence = _validate_evidence_urls(raw_evidence, valid_urls)
    logger.info(
        "Evidence extraction: %d raw items, %d after validation",
        len(raw_evidence.evidence),
        len(evidence.evidence),
    )

    citation_map = build_citation_map(search_results)
    valid_citation_ids = set(citation_map.keys())
    logger.info(
        "Citation map: %d sources mapped, IDs: %s",
        len(citation_map),
        sorted(valid_citation_ids),
    )

    source_quality = score_sources(search_results)
    logger.info("Source quality calculated: %d sources", len(source_quality))

    evidence_conf = score_evidence_confidence(
        evidence.evidence, citation_map, source_quality,
    )
    logger.info("Evidence confidence calculated: %d claims", len(evidence_conf))

    research_confidence = calculate_research_confidence(source_quality, evidence_conf)
    logger.info("Research confidence calculated: %.2f", research_confidence.overall_score)
    logger.info(
        "Research confidence level: %s",
        "high" if research_confidence.overall_score >= 0.85
        else "moderate" if research_confidence.overall_score >= 0.70
        else "low" if research_confidence.overall_score >= 0.50
        else "very_low",
    )

    sources = [
        Source(title=r["title"], url=r["url"])
        for r in search_results
    ]
    answer = _synthesize(
        topic, search_results, evidence, citation_map, research_confidence,
        conversation_history=conversation_history,
    )
    answer = validate_citations(answer, valid_citation_ids)

    try:
        grounding = assess_grounding(answer, sorted(valid_citation_ids))
        logger.info(
            "Grounding assessment: is_grounded=%s, score=%.2f, issues=%s",
            grounding.is_grounded,
            grounding.metrics.grounding_score,
            grounding.issues,
        )
    except Exception:
        logger.exception("Grounding analysis failed; treating as neutral.")
        grounding = None

    quality = validate_answer_quality(answer, valid_citation_ids)
    quality_flagged = not quality["valid"]
    grounding_flagged = grounding is not None and not grounding.is_grounded

    if not quality_flagged and not grounding_flagged:
        logger.info("Local answer quality and grounding checks passed.")
        return answer, True, sources

    reasons = []
    if quality_flagged:
        reasons.extend(quality["reasons"])
    if grounding_flagged:
        reasons.extend(grounding.issues if grounding else [])
    logger.warning(
        "Answer flagged by quality/grounding checks: %s",
        "; ".join(reasons),
    )

    try:
        verification = _verify_answer(
            answer, search_results, evidence, citation_map, grounding,
        )
    except Exception:
        logger.exception(
            "Answer verification failed; keeping synthesized answer."
        )
        return answer, True, sources

    if verification.overall_supported:
        logger.info("Answer verification completed: supported=True")
        return answer, True, sources

    logger.warning(
        "Answer verification found unsupported claims; triggering refinement."
    )

    try:
        refined_answer = _refine_answer(
            topic, answer, search_results, evidence, citation_map,
            research_confidence, verification, grounding,
        )
        refined_answer = validate_citations(refined_answer, valid_citation_ids)
        logger.info("Answer refinement completed successfully.")

        refined_quality = validate_answer_quality(refined_answer, valid_citation_ids)
        if not refined_quality["valid"]:
            logger.warning(
                "Refined answer still flagged by quality check: %s",
                "; ".join(refined_quality["reasons"]),
            )

        return refined_answer, True, sources
    except Exception:
        logger.exception(
            "Answer refinement failed; keeping original synthesized answer."
        )
        return answer, True, sources
