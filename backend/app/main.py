from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.health import router as health_router
from app.api.routes.gemini import router as gemini_router
from app.api.routes.research import router as research_router
from app.api.routes.report import router as report_router
from app.api.routes.search import router as search_router
from app.api.routes.presentation import router as presentation_router
from app.api.routes.forecast import router as forecast_router
from app.core.config import settings

app = FastAPI(title=settings.APP_NAME, environment=settings.ENVIRONMENT)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)

app.include_router(health_router)
app.include_router(gemini_router)
app.include_router(research_router)
app.include_router(report_router)
app.include_router(search_router)
app.include_router(presentation_router)
app.include_router(forecast_router)
