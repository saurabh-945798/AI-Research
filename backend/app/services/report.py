import logging

from app.agent.prompts.report_prompt import (
    REPORT_GENERATION_SYSTEM_PROMPT,
    REPORT_SECTION_REGENERATION_PROMPT,
)
from app.models.schemas import (
    ConversationMessage,
    ReportSection,
    ReportSectionType,
    Source,
    StructuredReport,
)
from app.services.llm import generate_structured_content
from app.tools.auto_chart_generator import auto_generate_charts, auto_generate_images
from app.tools.conversation import format_conversation_history
from app.tools.source_citation_engine import build_citations_for_report

logger = logging.getLogger(__name__)


def _build_sources_text(sources: list[Source]) -> str:
    if not sources:
        return "No sources provided."
    lines = []
    for i, s in enumerate(sources, 1):
        lines.append(f"[{i}] {s.title}\n    {s.url}")
    return "\n".join(lines)


def generate_report(
    topic: str,
    answer: str,
    sources: list[Source],
    conversation_history: list[ConversationMessage] | None = None,
) -> StructuredReport:
    """Generate a full structured report from research results."""
    sources_text = _build_sources_text(sources)
    conv_text = format_conversation_history(conversation_history) if conversation_history else ""

    user_prompt = (
        f"Research topic: {topic}\n\n"
        f"Research answer:\n\n{answer}\n\n"
        f"Sources:\n\n{sources_text}\n"
    )
    if conv_text:
        user_prompt += f"\nPrevious conversation context:\n\n{conv_text}\n"

    user_prompt += (
        "\nGenerate a professional research report based on the above. "
        "Return a JSON object matching the StructuredReport schema."
    )

    result = generate_structured_content(
        system_instruction=REPORT_GENERATION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=StructuredReport,
    )

    result.topic = topic
    if not result.title:
        result.title = f"Research Report: {topic}"
    if not result.subtitle:
        result.subtitle = f"AI-Generated Analysis \u2014 {topic}"

    report_text = "\n".join(filter(None, [
        result.executive_summary,
        result.introduction,
        "\n".join(result.key_findings),
        result.detailed_analysis,
        result.evidence_summary,
        result.conclusion,
    ]))
    combined_text = f"{answer}\n\n{report_text}"
    result.chart_plan = auto_generate_charts(combined_text, topic=topic, max_charts=8)
    result.image_plan = auto_generate_images(report_text, topic, max_images=2)

    citation_engine = build_citations_for_report(
        topic=topic,
        answer=answer,
        references=result.references,
        key_findings=result.key_findings,
        executive_summary=result.executive_summary,
        conclusion=result.conclusion,
    )
    result._citation_engine = citation_engine

    return result


def regenerate_report_section(
    topic: str,
    answer: str,
    sources: list[Source],
    section_type: ReportSectionType,
    current_sections: list[ReportSection],
    conversation_history: list[ConversationMessage] | None = None,
) -> ReportSection:
    """Regenerate a single section of an existing report."""
    sources_text = _build_sources_text(sources)
    conv_text = format_conversation_history(conversation_history) if conversation_history else ""

    other_sections_text = ""
    for sec in current_sections:
        if sec.section_type != section_type:
            content_preview = sec.content[:500] + "..." if len(sec.content) > 500 else sec.content
            other_sections_text += f"\n{sec.title}:\n{content_preview}\n"

    section_titles = {
        "executive_summary": "Executive Summary",
        "introduction": "Introduction",
        "key_findings": "Key Findings",
        "detailed_analysis": "Detailed Analysis",
        "evidence": "Evidence & Sources",
        "conclusion": "Conclusion",
        "references": "References",
    }
    target_title = section_titles.get(section_type, section_type)

    user_prompt = (
        f"Research topic: {topic}\n\n"
        f"Research answer:\n\n{answer}\n\n"
        f"Sources:\n\n{sources_text}\n\n"
        f"Section to regenerate: {target_title}\n\n"
    )
    if other_sections_text.strip():
        user_prompt += f"Other report sections (for context):\n{other_sections_text}\n\n"
    if conv_text:
        user_prompt += f"Previous conversation context:\n\n{conv_text}\n"

    user_prompt += (
        f"\nRegenerate only the '{target_title}' section. "
        "Return a JSON object with section_type, title, content, and items fields."
    )

    from app.models.schemas import ReportSection as ReportSectionSchema

    result = generate_structured_content(
        system_instruction=REPORT_SECTION_REGENERATION_PROMPT,
        user_prompt=user_prompt,
        response_schema=ReportSectionSchema,
    )

    return result
