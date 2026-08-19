from fastapi import APIRouter, HTTPException

from app.models.schemas import GeminiTestRequest, GeminiTestResponse
from app.services.gemini import generate_content

router = APIRouter()


@router.post("/test-gemini", response_model=GeminiTestResponse)
async def test_gemini(request: GeminiTestRequest):
    try:
        result = generate_content(request.prompt)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return GeminiTestResponse(response=result)
