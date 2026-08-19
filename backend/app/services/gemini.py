"""Google Gemini LLM provider.

Uses google-genai SDK with gemini-2.5-flash model.
Preserves original error messages for classification by llm.py.
"""

import logging
from typing import TypeVar

from google import genai
from google.genai import errors as gemini_errors
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-2.5-flash"

T = TypeVar("T", bound=BaseModel)


def _get_client() -> genai.Client:
    api_key = settings.validate_gemini_key()
    return genai.Client(api_key=api_key)


def generate_content(prompt: str) -> str:
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        return response.text
    except gemini_errors.APIError as e:
        msg = e.message if hasattr(e, "message") else str(e)
        logger.error("Gemini API error: %s", msg)
        raise RuntimeError(f"Gemini API error: {msg}") from e
    except Exception as e:
        msg = str(e)
        logger.error("Unexpected error calling Gemini: %s: %s", type(e).__name__, msg)
        raise RuntimeError(f"Gemini error: {type(e).__name__}: {msg}") from e


def generate_structured_content(
    system_instruction: str,
    user_prompt: str,
    response_schema: type[T],
) -> T:
    client = _get_client()
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=genai.types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
            ),
        )
        return response.parsed
    except gemini_errors.APIError as e:
        msg = e.message if hasattr(e, "message") else str(e)
        logger.error("Gemini API error: %s", msg)
        raise RuntimeError(f"Gemini API error: {msg}") from e
    except Exception as e:
        msg = str(e)
        logger.error("Unexpected error calling Gemini: %s: %s", type(e).__name__, msg)
        raise RuntimeError(f"Gemini error: {type(e).__name__}: {msg}") from e
