import logging

from app.agent.prompts.presentation_plan_prompt import (
    PRESENTATION_PLAN_SYSTEM_PROMPT,
    PRESENTATION_PLAN_USER_TEMPLATE,
)
from app.models.schemas import (
    ConversationMessage,
    PresentationConfiguration,
    PresentationPlan,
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


def plan_presentation(
    topic: str,
    answer: str,
    sources: list[Source],
    config: PresentationConfiguration,
    conversation_history: list[ConversationMessage] | None = None,
) -> PresentationPlan:
    sources_text = _build_sources_text(sources)
    numerical_data_text = _extract_numerical_data_text(answer, sources)
    conv_text = format_conversation_history(conversation_history) if conversation_history else ""

    user_prompt = PRESENTATION_PLAN_USER_TEMPLATE.format(
        topic=topic,
        answer=answer,
        sources_text=sources_text,
        numerical_data_text=numerical_data_text,
        slide_count=config.slide_count,
        style=config.style,
        font=config.font,
        audience=config.audience,
        charts=config.charts,
        images=config.images,
        include_diagrams=str(config.include_diagrams).lower(),
        include_speaker_notes=str(config.include_speaker_notes).lower(),
    )
    if conv_text:
        user_prompt += f"\nPrevious conversation context:\n\n{conv_text}\n"

    result = generate_structured_content(
        system_instruction=PRESENTATION_PLAN_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_schema=PresentationPlan,
    )

    result.title = result.title or topic
    result.subtitle = result.subtitle or "AI Research Presentation"
    result.theme = config.style
    result.audience = config.audience

    return result
