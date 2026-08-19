import logging

from app.models.schemas import ConversationMessage

logger = logging.getLogger(__name__)

_MAX_MESSAGES = 10


def trim_conversation_history(
    history: list[ConversationMessage],
    max_messages: int = _MAX_MESSAGES,
) -> list[ConversationMessage]:
    """Keep only the most recent messages within the context window."""
    if len(history) <= max_messages:
        return list(history)
    trimmed = history[-max_messages:]
    logger.debug(
        "Trimmed conversation history from %d to %d messages",
        len(history),
        len(trimmed),
    )
    return trimmed


def format_conversation_history(
    history: list[ConversationMessage],
) -> str:
    """Format conversation history into a labeled text block for LLM prompts."""
    if not history:
        return ""
    trimmed = trim_conversation_history(history)
    lines = ["Previous conversation:"]
    for msg in trimmed:
        label = "User" if msg.role == "user" else "Assistant"
        lines.append(f"{label}: {msg.content}")
    return "\n".join(lines)
