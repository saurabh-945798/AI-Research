from fastapi import APIRouter, HTTPException

from app.models.schemas import SearchRequest, SearchResponse, SearchResult
from app.tools.web_search import search_web

router = APIRouter()


@router.post("/test-search", response_model=SearchResponse)
async def test_search(request: SearchRequest):
    try:
        raw_results = search_web(request.query)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    results = [
        SearchResult(
            title=r.get("title", ""),
            url=r.get("url", ""),
            snippet=r.get("content", ""),
        )
        for r in raw_results
    ]
    return SearchResponse(query=request.query, results=results)
