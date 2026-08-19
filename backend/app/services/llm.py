"""LLM abstraction layer with retry, failover, and error classification.

Provider flow:
  Primary → retry transient → fallback → retry transient → fail

Retries use bounded exponential backoff:
  attempt 1: immediate
  attempt 2: wait 1-2s
  attempt 3: wait 2-4s

Transient errors are retried. Permanent errors fail immediately.
"""

import logging
import re
import time
import random
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_MAX_RETRIES = 3
_BASE_DELAY = 1.0
_MAX_DELAY = 8.0

_PROVIDER_MODULES = {
    "gemini": "app.services.gemini",
    "groq": "app.services.groq",
}

_TRANSIENT_KEYWORDS = [
    "429", "rate limit", "rate_limit", "ratelimit",
    "high demand", "overloaded", "temporary", "temporarily",
    "unavailable", "timeout", "timed out", "deadline",
    "500", "502", "503", "504",
    "server error", "internal error", "try again",
    "capacity", "throttl", "congestion", "busy",
]


@dataclass
class ProviderError(Exception):
    provider: str
    model: str
    message: str
    retryable: bool = False
    status_code: int | None = None

    def __str__(self) -> str:
        return f"[{self.provider}/{self.model}] (retryable={self.retryable}) {self.message}"


def classify_error(provider: str, exc: Exception) -> ProviderError:
    """Classify an exception as transient or permanent."""
    msg = str(exc).lower()
    model = _get_model_name(provider)
    status_code = _extract_status_code(msg)

    retryable = any(kw in msg for kw in _TRANSIENT_KEYWORDS)

    if status_code:
        if status_code == 429:
            retryable = True
        elif 500 <= status_code < 600:
            retryable = True
        elif status_code in (401, 403):
            retryable = False

    return ProviderError(
        provider=provider,
        model=model,
        message=str(exc)[:500],
        retryable=retryable,
        status_code=status_code,
    )


def _get_model_name(provider: str) -> str:
    if provider == "groq":
        return settings.GROQ_MODEL
    if provider == "gemini":
        return "gemini-2.5-flash"
    return "unknown"


def _extract_status_code(msg: str) -> int | None:
    m = re.search(r"\bstatus[_ ]?(?:code)?[:\s]+(\d{3})\b", msg)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d{3})\b", msg)
    if m:
        code = int(m.group(1))
        if 100 <= code < 600:
            return code
    return None


def _load_provider(name: str):
    module_path = _PROVIDER_MODULES.get(name)
    if not module_path:
        raise ValueError(f"Unknown LLM provider: {name}")
    import importlib
    return importlib.import_module(module_path)


def _should_retry(error: ProviderError, attempt: int) -> bool:
    return error.retryable and attempt < _MAX_RETRIES


def _backoff_delay(attempt: int) -> float:
    delay = min(_BASE_DELAY * (2 ** (attempt - 1)), _MAX_DELAY)
    jitter = random.uniform(0, delay * 0.3)
    return delay + jitter


def _run_with_retry(provider_name: str, fn, label: str):
    """Call fn() with retries on transient errors. Raises last error on failure."""
    provider = _load_provider(provider_name)
    last_error = None

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            logger.info("[LLM] %s attempt %d/%d", provider_name, attempt, _MAX_RETRIES)
            return fn(provider)
        except Exception as exc:
            error = classify_error(provider_name, exc)
            last_error = error

            if _should_retry(error, attempt):
                delay = _backoff_delay(attempt)
                logger.warning(
                    "[LLM] %s transient failure (attempt %d/%d): %s. "
                    "Retrying in %.1fs...",
                    provider_name, attempt, _MAX_RETRIES,
                    error.message[:200], delay,
                )
                time.sleep(delay)
            else:
                logger.error(
                    "[LLM] %s permanent failure (attempt %d/%d): %s",
                    provider_name, attempt, _MAX_RETRIES,
                    error.message[:200],
                )
                break

    raise last_error


def generate_content(prompt: str) -> str:
    primary_name = settings.LLM_PRIMARY
    fallback_name = settings.LLM_FALLBACK

    logger.info("[LLM] Primary provider: %s", primary_name)

    try:
        result = _run_with_retry(
            primary_name,
            lambda p: p.generate_content(prompt),
            "generate_content",
        )
        logger.info("[LLM] %s succeeded for generate_content", primary_name)
        return result
    except Exception as exc:
        primary_error = exc if isinstance(exc, ProviderError) else classify_error(primary_name, exc)
        logger.warning(
            "[LLM] %s unavailable after retries for generate_content: %s",
            primary_name, str(primary_error.message)[:200],
        )

    if fallback_name == primary_name:
        raise ProviderUnavailableError(
            f"LLM provider '{primary_name}' failed and no distinct fallback is configured.",
            retryable=primary_error.retryable,
        )

    logger.info("[LLM] Falling back to %s for generate_content", fallback_name)

    try:
        result = _run_with_retry(
            fallback_name,
            lambda p: p.generate_content(prompt),
            "generate_content",
        )
        logger.info("[LLM] %s succeeded for generate_content (fallback)", fallback_name)
        return result
    except Exception as exc:
        fallback_error = exc if isinstance(exc, ProviderError) else classify_error(fallback_name, exc)
        logger.error(
            "[LLM] All providers failed for generate_content. Primary: %s, Fallback: %s",
            primary_name, fallback_name,
        )
        raise ProviderUnavailableError(
            f"All LLM providers failed. Primary '{primary_name}' and fallback '{fallback_name}'.",
            retryable=True,
        ) from exc


def generate_structured_content(
    system_instruction: str,
    user_prompt: str,
    response_schema: type[T],
) -> T:
    primary_name = settings.LLM_PRIMARY
    fallback_name = settings.LLM_FALLBACK

    logger.info("[LLM] Primary provider: %s", primary_name)

    try:
        result = _run_with_retry(
            primary_name,
            lambda p: p.generate_structured_content(
                system_instruction=system_instruction,
                user_prompt=user_prompt,
                response_schema=response_schema,
            ),
            "generate_structured_content",
        )
        logger.info("[LLM] %s succeeded for generate_structured_content", primary_name)
        return result
    except Exception as exc:
        primary_error = exc if isinstance(exc, ProviderError) else classify_error(primary_name, exc)
        logger.warning(
            "[LLM] %s unavailable after retries for generate_structured_content: %s",
            primary_name, str(primary_error.message)[:200],
        )

    if fallback_name == primary_name:
        raise ProviderUnavailableError(
            f"LLM provider '{primary_name}' failed and no distinct fallback is configured.",
            retryable=primary_error.retryable,
        )

    logger.info("[LLM] Falling back to %s for generate_structured_content", fallback_name)

    try:
        result = _run_with_retry(
            fallback_name,
            lambda p: p.generate_structured_content(
                system_instruction=system_instruction,
                user_prompt=user_prompt,
                response_schema=response_schema,
            ),
            "generate_structured_content",
        )
        logger.info("[LLM] %s succeeded for generate_structured_content (fallback)", fallback_name)
        return result
    except Exception as exc:
        fallback_error = exc if isinstance(exc, ProviderError) else classify_error(fallback_name, exc)
        logger.error(
            "[LLM] All providers failed for generate_structured_content. Primary: %s, Fallback: %s",
            primary_name, fallback_name,
        )
        raise ProviderUnavailableError(
            f"All LLM providers failed. Primary '{primary_name}' and fallback '{fallback_name}'.",
            retryable=True,
        ) from exc


class ProviderUnavailableError(RuntimeError):
    """Raised when all configured LLM providers are unavailable."""

    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable
