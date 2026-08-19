from fastapi import APIRouter, HTTPException

from app.agent.agent import WebSearchError, research_topic
from app.models.schemas import ResearchRequest, ResearchResponse
from app.tools.conversation import trim_conversation_history

router = APIRouter()


@router.post("/research", response_model=ResearchResponse)
async def research(request: ResearchRequest):
    topic = request.trimmed_topic
    if not topic:
        raise HTTPException(status_code=400, detail="Topic cannot be empty.")
    try:
        history = trim_conversation_history(request.conversation_history)
        answer, used_web_search, sources = research_topic(topic, history)
    except WebSearchError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return ResearchResponse(
        answer=answer,
        used_web_search=used_web_search,
        sources=sources,
    )
