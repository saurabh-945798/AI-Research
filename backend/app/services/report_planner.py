import logging

from app.agent.prompts.report_plan_prompt import (
    REPORT_PLAN_SYSTEM_PROMPT,
    REPORT_PLAN_USER_TEMPLATE,
)
from app.models.schemas import (
    ConversationMessage,
    ReportConfiguration,
    ReportPlan,
    Source,
)
from app.services.llm import generate_structured_content
from app.tools.chart_data import extract_numerical_data
from app.tools.conversation import format_conversation_history

logger = logging.getLogger(__name__)


def _build_sources_text(sources: list[Source]) -> str:
    if not sources:
        return "No sources provided."
    lines = []
    for i, s in enumerate(sources, 1):
        snippet = ""
        if hasattr(s, "snippet") and s.snippet:
            snippet = f"\n    Snippet: {s.snippet[:200]}"
        elif hasattr(s, "content") and s.content:
            snippet = f"\n    Content: {s.content[:200]}"
        lines.append(f"[{i}] {s.title}\n    {s.url}{snippet}")
    return "\n".join(lines)


def _extract_numerical_data_text(answer: str, sources: list[Source]) -> str:
    all_text = answer
    for s in sources:
        snippet = getattr(s, "snippet", None) or getattr(s, "content", None) or ""
        if snippet:
            all_text += "\n" + snippet[:500]
    data_points = extract_numerical_data(all_text)
    if not data_points:
        return "No explicit numerical data found in the research. Charts should only be created if explicit numbers exist in the research answer."
    lines = []
    for i, dp in enumerate(data_points, 1):
        label = dp.get("label", "Unknown")
        value = dp.get("value", 0)
        context = dp.get("context", "")[:100]
        lines.append(f"{i}. {label}: {value} (from: \"{context}\")")
    return "\n".join(lines)


def plan_report(
    topic: str,
    answer: str,
    sources: list[Source],
    config: ReportConfiguration,
    conversation_history: list[ConversationMessage] | None = None,
) -> ReportPlan:
    sources_text = _build_sources_text(sources)
    numerical_data_text = _extract_numerical_data_text(answer, sources)
    conv_text = format_conversation_history(conversation_history) if conversation_history else ""

    user_prompt = REPORT_PLAN_USER_TEMPLATE.format(
        topic=topic,
        answer=answer,
        sources_text=sources_text,
        numerical_data_text=numerical_data_text,
        length=config.length,
        style=config.style,
        chart_preference=config.chart_preference,
        image_preference=config.image_preference,
        include_methodology=str(config.visual_preferences.include_methodology).lower(),
        include_research_confidence=str(config.visual_preferences.include_research_confidence).lower(),
        include_references=str(config.visual_preferences.include_references).lower(),
    )
    if conv_text:
        user_prompt += f"\nPrevious conversation context:\n\n{conv_text}\n"

    result = generate_structured_content(
        system_instruction=REPORT_PLAN_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=ReportPlan,
    )

    result.title = result.title or f"Research Report: {topic}"
    result.subtitle = result.subtitle or f"AI-Generated Analysis \u2014 {topic}"
    result.style = config.style
    result.length = config.length

    return result
