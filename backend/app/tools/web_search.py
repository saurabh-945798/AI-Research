import logging

from tavily import TavilyClient
from tavily.errors import (
    ForbiddenError,
    InvalidAPIKeyError,
    MissingAPIKeyError,
    UsageLimitExceededError,
)

from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_client() -> TavilyClient:
    api_key = settings.validate_tavily_key()
    return TavilyClient(api_key=api_key)


def search_web(query: str, max_results: int = 5) -> list[dict]:
    client = _get_client()
    try:
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="basic",
            include_answer=False,
        )
        return response.get("results", [])
    except MissingAPIKeyError as e:
        raise ValueError(f"Tavily auth error: {e}") from e
    except InvalidAPIKeyError as e:
        raise ValueError(f"Tavily auth error: {e}") from e
    except ForbiddenError as e:
        raise ValueError(f"Tavily access denied: {e}") from e
    except UsageLimitExceededError as e:
        raise ValueError(f"Tavily usage limit exceeded: {e}") from e
    except Exception as e:
        logger.error("Tavily search error: %s: %s", type(e).__name__, e)
        raise RuntimeError(f"Tavily search failed ({type(e).__name__}): {e}") from e
