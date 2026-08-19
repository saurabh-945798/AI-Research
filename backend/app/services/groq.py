import json
import logging
from typing import TypeVar

from groq import Groq
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _get_client() -> Groq:
    api_key = settings.validate_groq_key()
    return Groq(api_key=api_key)


def _sanitize_for_groq(schema: dict) -> dict:
    """Recursively sanitize a Pydantic JSON schema for Groq strict structured output.

    For every object-type node ensures:
    - additionalProperties is false
    - required contains every key present in properties
    """
    if not isinstance(schema, dict):
        return schema

    if schema.get("type") == "object":
        schema["additionalProperties"] = False
        if "properties" not in schema:
            schema["properties"] = {}
        props = schema.get("properties")
        if isinstance(props, dict) and props:
            schema["required"] = list(props.keys())

    for key in ("properties", "patternProperties"):
        if key in schema and isinstance(schema[key], dict):
            for prop_schema in schema[key].values():
                _sanitize_for_groq(prop_schema)

    if "items" in schema:
        if isinstance(schema["items"], dict):
            _sanitize_for_groq(schema["items"])
        elif isinstance(schema["items"], list):
            for item in schema["items"]:
                _sanitize_for_groq(item)

    if "$defs" in schema and isinstance(schema["$defs"], dict):
        for def_schema in schema["$defs"].values():
            _sanitize_for_groq(def_schema)

    for compositor in ("anyOf", "oneOf", "allOf"):
        if compositor in schema and isinstance(schema[compositor], list):
            for sub in schema[compositor]:
                _sanitize_for_groq(sub)

    if "prefixItems" in schema and isinstance(schema["prefixItems"], list):
        for item in schema["prefixItems"]:
            _sanitize_for_groq(item)

    return schema


def _pydantic_to_json_schema(model: type[BaseModel]) -> dict:
    raw = model.model_json_schema()
    _sanitize_for_groq(raw)
    return raw


def generate_content(prompt: str) -> str:
    client = _get_client()
    model = settings.GROQ_MODEL
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content
    except Exception as e:
        safe_msg = str(e)
        safe_msg = safe_msg.replace(settings.GROQ_API_KEY, "***")
        logger.error("Groq provider failed: %s: %s", type(e).__name__, safe_msg)
        raise RuntimeError(f"Groq error: {safe_msg}") from e


def generate_structured_content(
    system_instruction: str,
    user_prompt: str,
    response_schema: type[T],
) -> T:
    client = _get_client()
    model = settings.GROQ_MODEL
    json_schema = _pydantic_to_json_schema(response_schema)
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_prompt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": response_schema.__name__,
                    "strict": True,
                    "schema": json_schema,
                },
            },
        )
        raw = response.choices[0].message.content
        parsed = json.loads(raw)
        return response_schema.model_validate(parsed)
    except Exception as e:
        safe_msg = str(e)
        safe_msg = safe_msg.replace(settings.GROQ_API_KEY, "***")
        logger.error("Groq provider failed (structured): %s: %s", type(e).__name__, safe_msg)
        raise RuntimeError(f"Groq error: {safe_msg}") from e
