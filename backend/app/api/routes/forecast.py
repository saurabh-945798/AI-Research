"""Forecast API routes."""
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.schemas import (
    ForecastConfiguration,
    ForecastInput,
    ForecastOutputSchema,
    ForecastRequest,
    ForecastScenario,
    ForecastInsightItem,
)
from app.tools.forecast_engine import ForecastEngine

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/forecast")
async def run_forecast(request: ForecastRequest):
    try:
        engine = ForecastEngine()
        data = request.data
        config = data.config or ForecastConfiguration()

        result = engine.run(
            date_labels=data.date_labels,
            values=data.values,
            metric_name=data.metric_name,
            forecast_horizon=config.forecast_horizon,
            source_ids=config.source_ids,
            confidence_level=config.confidence_level,
        )

        scenarios = {}
        for key, sc in result.scenarios.items():
            scenarios[key] = ForecastScenario(
                name=sc.name,
                values=sc.values,
                assumptions=sc.assumptions,
                growth_adjustment=sc.growth_adjustment,
            )

        insights = [
            ForecastInsightItem(
                category=ins.category,
                title=ins.title,
                description=ins.description,
                severity=ins.severity,
            )
            for ins in result.insights
        ]

        return ForecastOutputSchema(
            status=result.status,
            forecast_available=result.forecast_available,
            metric_name=result.metric_name,
            historical_period=result.historical_period,
            forecast_period=result.forecast_period,
            historical_labels=result.historical_labels,
            historical_values=result.historical_values,
            forecast_labels=result.forecast_labels,
            forecast_values=result.forecast_values,
            model_used=result.model_used,
            baseline_model=result.baseline_model,
            trend_direction=result.trend.direction if result.trend else "",
            trend_growth_rate=result.trend.avg_growth if result.trend else 0.0,
            trend_cagr=result.trend.cagr if result.trend else None,
            trend_volatility=result.trend.volatility if result.trend else 0.0,
            scenarios=scenarios,
            uncertainty_lower=result.uncertainty.lower_bound if result.uncertainty else [],
            uncertainty_upper=result.uncertainty.upper_bound if result.uncertainty else [],
            uncertainty_level=result.uncertainty.confidence_level if result.uncertainty else 0.80,
            validation_metrics=result.validation_metrics,
            assumptions=result.assumptions,
            limitations=result.limitations,
            insights=insights,
            recommendations=result.recommendations,
            source_ids=result.source_ids,
            reason=result.reason,
        )
    except Exception as e:
        logger.exception("Forecast failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail=f"Forecast failed: {e}")


@router.post("/forecast/chart")
async def forecast_chart(request: ForecastRequest):
    try:
        engine = ForecastEngine()
        data = request.data
        config = data.config or ForecastConfiguration()

        result = engine.run(
            date_labels=data.date_labels,
            values=data.values,
            metric_name=data.metric_name,
            forecast_horizon=config.forecast_horizon,
            source_ids=config.source_ids,
            confidence_level=config.confidence_level,
        )

        if not result.forecast_available:
            raise HTTPException(status_code=422, detail=result.reason or "Forecast not available")

        forecast_png, scenario_png = engine.render_charts(result)

        if not forecast_png:
            raise HTTPException(status_code=500, detail="Failed to render forecast chart")

        from io import BytesIO
        import zipfile

        zip_buf = BytesIO()
        with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("forecast_chart.png", forecast_png)
            if scenario_png:
                zf.writestr("scenario_chart.png", scenario_png)
        zip_buf.seek(0)

        return Response(
            content=zip_buf.read(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="forecast_charts.zip"'},
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Forecast chart failed: %s: %s", type(e).__name__, e)
        raise HTTPException(status_code=500, detail=f"Forecast chart failed: {e}")
