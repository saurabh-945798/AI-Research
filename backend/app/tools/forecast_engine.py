"""Forecast & Scenario Intelligence Engine.

Modular engine for time-series forecasting, scenario analysis, uncertainty
quantification, and integration with the existing report/PPT/PDF pipeline.

Components:
- DataValidator: input validation
- TimeSeriesAnalyzer: trend detection, statistics
- ForecastModelSelector: model selection, fitting, backtesting
- ScenarioEngine: base/best/worst scenarios
- UncertaintyAnalyzer: prediction intervals
- ForecastInsightEngine: insights, risks, recommendations
- ForecastCitationMapper: integrate with SourceCitationEngine
- ForecastValidator: QA checks
- ForecastEngine: orchestrates all components
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

try:
    from scipy import stats as sp_stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


# ═══════════════════════════════════════════════════════════════════════════════
# DATA STRUCTURES
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class ValidationResult:
    valid: bool
    reason: str = ""
    date_labels: list[str] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    detected_interval: str = ""
    n_observations: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class TrendAnalysis:
    direction: str = "stable"
    growth_rate: float = 0.0
    cagr: float | None = None
    avg_growth: float = 0.0
    volatility: float = 0.0
    recent_momentum: float = 0.0
    acceleration: float = 0.0
    min_value: float = 0.0
    max_value: float = 0.0
    mean_value: float = 0.0
    std_value: float = 0.0
    period_over_period: list[float] = field(default_factory=list)
    has_seasonality: bool = False
    seasonality_period: int = 0
    structural_breaks: list[int] = field(default_factory=list)
    outliers: list[int] = field(default_factory=list)


@dataclass
class ModelResult:
    model_name: str
    fitted_values: list[float] = field(default_factory=list)
    forecast_values: list[float] = field(default_factory=list)
    params: dict[str, Any] = field(default_factory=dict)
    mae: float = float("inf")
    rmse: float = float("inf")
    mape: float | None = None
    smape: float | None = None
    aic: float | None = None
    is_baseline: bool = False


@dataclass
class ScenarioResult:
    name: str
    values: list[float] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    growth_adjustment: float = 0.0
    label: str = ""


@dataclass
class UncertaintyResult:
    lower_bound: list[float] = field(default_factory=list)
    upper_bound: list[float] = field(default_factory=list)
    confidence_level: float = 0.80
    method: str = ""


@dataclass
class ForecastInsight:
    category: str = ""
    title: str = ""
    description: str = ""
    severity: str = "info"


@dataclass
class ForecastOutput:
    status: str = "success"
    forecast_available: bool = False
    metric_name: str = ""
    historical_labels: list[str] = field(default_factory=list)
    historical_values: list[float] = field(default_factory=list)
    forecast_labels: list[str] = field(default_factory=list)
    forecast_values: list[float] = field(default_factory=list)
    model_used: str = ""
    baseline_model: str = ""
    trend: TrendAnalysis | None = None
    scenarios: dict[str, ScenarioResult] = field(default_factory=dict)
    uncertainty: UncertaintyResult | None = None
    validation_metrics: dict[str, Any] = field(default_factory=dict)
    assumptions: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    insights: list[ForecastInsight] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    source_ids: list[int] = field(default_factory=list)
    forecast_period: str = ""
    historical_period: str = ""
    chart_spec_index: int = -1
    scenario_chart_index: int = -1
    reason: str = ""


# ═══════════════════════════════════════════════════════════════════════════════
# DATA VALIDATOR
# ═══════════════════════════════════════════════════════════════════════════════

class DataValidator:
    MIN_OBSERVATIONS = 4

    def validate(self, date_labels: list[str], values: list[float]) -> ValidationResult:
        if not date_labels or not values:
            return ValidationResult(valid=False, reason="No data provided")
        if len(date_labels) != len(values):
            return ValidationResult(
                valid=False,
                reason=f"Date count ({len(date_labels)}) != value count ({len(values)})",
            )

        clean_labels, clean_values, warnings = [], [], []

        for i, (lbl, val) in enumerate(zip(date_labels, values)):
            if lbl is None or str(lbl).strip() == "":
                warnings.append(f"Missing date at index {i}")
                continue
            if val is None or not isinstance(val, (int, float)):
                warnings.append(f"Non-numeric value at index {i}")
                continue
            if math.isnan(val) or math.isinf(val):
                warnings.append(f"NaN/Inf value at index {i}, replaced with 0")
                val = 0.0
            clean_labels.append(str(lbl).strip())
            clean_values.append(float(val))

        if len(clean_labels) < 2:
            return ValidationResult(
                valid=False,
                reason="Fewer than 2 valid data points after cleaning",
                warnings=warnings,
            )

        dupes = [i for i in range(1, len(clean_labels)) if clean_labels[i] == clean_labels[i - 1]]
        if dupes:
            warnings.append(f"Duplicate dates at indices: {dupes}")

        interval = self._detect_interval(clean_labels)
        n = len(clean_labels)

        if n < self.MIN_OBSERVATIONS:
            warnings.append(
                f"Limited data ({n} observations). Forecasts will be conservative."
            )

        return ValidationResult(
            valid=True,
            date_labels=clean_labels,
            values=clean_values,
            detected_interval=interval,
            n_observations=n,
            warnings=warnings,
        )

    def _detect_interval(self, labels: list[str]) -> str:
        parsed = self._parse_labels(labels)
        if parsed is not None:
            diffs = [parsed[i + 1] - parsed[i] for i in range(len(parsed) - 1)]
            if diffs:
                avg_diff = sum(diffs) / len(diffs)
                if avg_diff >= 0.8:
                    return "yearly"
                if avg_diff >= 0.2:
                    return "quarterly"
                return "monthly"
        parsed_dt = self._parse_date_labels(labels)
        if parsed_dt is not None:
            diffs = [(parsed_dt[i + 1] - parsed_dt[i]).days for i in range(len(parsed_dt) - 1)]
            if diffs:
                avg_diff = sum(diffs) / len(diffs)
                if avg_diff <= 1.5:
                    return "daily"
                if avg_diff <= 8:
                    return "weekly"
                if avg_diff <= 35:
                    return "monthly"
                if avg_diff <= 100:
                    return "quarterly"
                if avg_diff <= 400:
                    return "yearly"
        return "unknown"

    def _parse_labels(self, labels: list[str]) -> list[int] | None:
        integers = []
        for lbl in labels:
            m = re.match(r"^\d{4}$", lbl.strip())
            if m:
                integers.append(int(m.group(0)))
            else:
                return None
        return integers if len(integers) == len(labels) else None

    def _parse_date_labels(self, labels: list[str]) -> list[datetime] | None:
        dates = []
        for lbl in labels:
            parsed = None
            for fmt in ["%Y-%m-%d", "%Y-%m", "%m/%Y", "%d/%m/%Y"]:
                try:
                    parsed = datetime.strptime(lbl.strip(), fmt)
                    break
                except ValueError:
                    continue
            if parsed is None:
                return None
            dates.append(parsed)
        return dates if len(dates) == len(labels) else None

    def suggest_forecast_horizon(self, n_observations: int, interval: str) -> int:
        if n_observations < 4:
            return 0
        if n_observations < 6:
            return 2
        if interval == "yearly":
            return min(max(3, n_observations // 2), 6)
        if interval == "quarterly":
            return min(max(4, n_observations // 4), 12)
        if interval == "monthly":
            return min(max(6, n_observations // 6), 12)
        return min(max(3, n_observations // 4), 6)


# ═══════════════════════════════════════════════════════════════════════════════
# TIME SERIES ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════

class TimeSeriesAnalyzer:

    def analyze(
        self, labels: list[str], values: list[float], interval: str = "yearly"
    ) -> TrendAnalysis:
        arr = np.array(values, dtype=float)
        n = len(arr)
        result = TrendAnalysis()

        result.min_value = float(np.min(arr))
        result.max_value = float(np.max(arr))
        result.mean_value = float(np.mean(arr))
        result.std_value = float(np.std(arr)) if n > 1 else 0.0

        pops = []
        for i in range(1, n):
            if arr[i - 1] != 0:
                pops.append(float((arr[i] - arr[i - 1]) / abs(arr[i - 1])))
            else:
                pops.append(0.0)
        result.period_over_period = pops

        if pops:
            result.avg_growth = float(np.mean(pops))
            if n > 1:
                result.volatility = float(np.std(pops))

        if n >= 2:
            recent = pops[-1] if pops else 0.0
            result.recent_momentum = recent
            if len(pops) >= 2:
                result.acceleration = pops[-1] - pops[-2]

        if result.avg_growth > 0.02:
            result.direction = "growing"
        elif result.avg_growth < -0.02:
            result.direction = "declining"
        else:
            result.direction = "stable"

        if interval == "yearly" and arr[0] > 0 and arr[-1] > 0 and n >= 3:
            try:
                result.cagr = float((arr[-1] / arr[0]) ** (1.0 / (n - 1)) - 1.0)
            except (ZeroDivisionError, ValueError):
                result.cagr = None

        if n >= 4:
            result.has_seasonality, result.seasonality_period = self._detect_seasonality(arr)

        result.structural_breaks = self._detect_breaks(arr)
        result.outliers = self._detect_outliers(arr)

        return result

    def _detect_seasonality(self, arr: np.ndarray) -> tuple[bool, int]:
        n = len(arr)
        if n < 8:
            return False, 0
        for period in [4, 6, 12]:
            if n >= 2 * period:
                corr_vals = []
                for lag in range(1, min(period + 1, n)):
                    if lag < n:
                        c = np.corrcoef(arr[:-lag], arr[lag:])[0, 1]
                        if not np.isnan(c):
                            corr_vals.append(c)
                if corr_vals and max(corr_vals) > 0.6:
                    return True, period
        return False, 0

    def _detect_breaks(self, arr: np.ndarray) -> list[int]:
        n = len(arr)
        if n < 6:
            return []
        breaks = []
        for i in range(2, n - 2):
            left_mean = float(np.mean(arr[max(0, i - 2):i]))
            right_mean = float(np.mean(arr[i:min(n, i + 2)]))
            overall_std = float(np.std(arr)) if n > 1 else 1.0
            if overall_std > 0 and abs(right_mean - left_mean) > 1.5 * overall_std:
                breaks.append(i)
        return breaks

    def _detect_outliers(self, arr: np.ndarray) -> list[int]:
        if len(arr) < 4:
            return []
        q1, q3 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
        iqr = q3 - q1
        if iqr == 0:
            return []
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        return [int(i) for i, v in enumerate(arr) if v < lower or v > upper]


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class _NaiveModel:
    name = "Naive"

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        last = float(arr[-1])
        fitted = [last] * len(arr)
        forecast = [last] * horizon
        return ModelResult(
            model_name=self.name,
            fitted_values=fitted,
            forecast_values=forecast,
            is_baseline=True,
            params={"last_value": last},
        )


class _MovingAverageModel:
    name = "Moving Average"

    def __init__(self, window: int = 3):
        self.window = window

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        n = len(arr)
        w = min(self.window, n)
        fitted = []
        for i in range(n):
            start = max(0, i - w + 1)
            fitted.append(float(np.mean(arr[start:i + 1])))
        last_window = arr[-w:]
        forecast_val = float(np.mean(last_window))
        forecast = [forecast_val] * horizon
        return ModelResult(
            model_name=f"{self.name}(w={w})",
            fitted_values=fitted,
            forecast_values=forecast,
            params={"window": w},
        )


class _LinearTrendModel:
    name = "Linear Trend"

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        n = len(arr)
        x = np.arange(n, dtype=float)
        slope, intercept = np.polyfit(x, arr, 1)
        fitted = (slope * x + intercept).tolist()
        future_x = np.arange(n, n + horizon, dtype=float)
        forecast = (slope * future_x + intercept).tolist()
        return ModelResult(
            model_name=self.name,
            fitted_values=fitted,
            forecast_values=forecast,
            params={"slope": float(slope), "intercept": float(intercept)},
        )


class _ExponentialSmoothingModel:
    name = "Exponential Smoothing"

    def __init__(self, alpha: float = 0.3):
        self.alpha = alpha

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        n = len(arr)
        fitted = [float(arr[0])]
        for i in range(1, n):
            fitted.append(self.alpha * float(arr[i]) + (1 - self.alpha) * fitted[-1])
        forecast_val = fitted[-1]
        forecast = [forecast_val] * horizon
        return ModelResult(
            model_name=f"{self.name}(a={self.alpha})",
            fitted_values=fitted,
            forecast_values=forecast,
            params={"alpha": self.alpha, "last_level": fitted[-1]},
        )


class _HoltModel:
    name = "Holt Linear"

    def __init__(self, alpha: float = 0.3, beta: float = 0.1):
        self.alpha = alpha
        self.beta = beta

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        n = len(arr)
        level = float(arr[0])
        trend = 0.0
        fitted = [level]
        for i in range(1, n):
            prev_level = level
            level = self.alpha * float(arr[i]) + (1 - self.alpha) * (level + trend)
            trend = self.beta * (level - prev_level) + (1 - self.beta) * trend
            fitted.append(level + trend)
        forecast = [level + trend * (i + 1) for i in range(horizon)]
        return ModelResult(
            model_name=f"{self.name}(a={self.alpha},b={self.beta})",
            fitted_values=fitted,
            forecast_values=forecast,
            params={"alpha": self.alpha, "beta": self.beta, "level": level, "trend": trend},
        )


class _HoltWintersModel:
    name = "Holt-Winters"

    def __init__(self, alpha: float = 0.3, beta: float = 0.1, gamma: float = 0.1, period: int = 4):
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.period = period

    def fit_predict(self, values: list[float], horizon: int) -> ModelResult:
        arr = np.array(values, dtype=float)
        n = len(arr)
        p = min(self.period, n // 2) if n >= 4 else 2

        level = float(np.mean(arr[:p]))
        trend_val = (float(np.mean(arr[p:2 * p])) - float(np.mean(arr[:p]))) / p if n >= 2 * p else 0.0
        seasonal = [0.0] * p
        if n >= p:
            for i in range(p):
                seasonal[i] = float(arr[i]) - level

        fitted = []
        for i in range(n):
            s = seasonal[i % p]
            prev_level = level
            level = self.alpha * (float(arr[i]) - s) + (1 - self.alpha) * (level + trend_val)
            trend_val = self.beta * (level - prev_level) + (1 - self.beta) * trend_val
            seasonal[i % p] = self.gamma * (float(arr[i]) - level) + (1 - self.gamma) * s
            fitted.append(level + trend_val + seasonal[i % p])

        forecast = []
        for i in range(horizon):
            forecast.append(level + trend_val * (i + 1) + seasonal[(n + i) % p])

        return ModelResult(
            model_name=f"{self.name}(p={p})",
            fitted_values=fitted,
            forecast_values=forecast,
            params={"alpha": self.alpha, "beta": self.beta, "gamma": self.gamma, "period": p},
        )


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST MODEL SELECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastModelSelector:

    def select_and_forecast(
        self,
        values: list[float],
        horizon: int,
        trend: TrendAnalysis,
        backtest: bool = True,
    ) -> ModelResult:
        candidates = self._build_candidates(values, trend)
        baseline = _NaiveModel().fit_predict(values, horizon)

        if backtest and len(values) >= 6:
            baseline_model = _NaiveModel()
            self._backtest(baseline_model, values)
            baseline.mae = baseline_model.mae
            baseline.rmse = baseline_model.rmse
            baseline.mape = getattr(baseline_model, "mape", None)
            baseline.smape = getattr(baseline_model, "smape", None)
            for model in candidates:
                self._backtest(model, values)
            best = min(candidates, key=lambda m: m.rmse)
            if best.rmse >= baseline.rmse:
                return baseline
            result = best.fit_predict(values, horizon)
            result.mae = best.mae
            result.rmse = best.rmse
            result.mape = getattr(best, "mape", None)
            result.smape = getattr(best, "smape", None)
            return result

        for model in candidates:
            result = model.fit_predict(values, horizon)
            if not result.forecast_values or any(
                not isinstance(v, (int, float)) or math.isnan(v)
                for v in result.forecast_values
            ):
                continue
            return result

        return baseline

    def _build_candidates(
        self, values: list[float], trend: TrendAnalysis
    ) -> list[Any]:
        n = len(values)
        candidates = [
            _MovingAverageModel(window=min(3, n)),
            _LinearTrendModel(),
            _ExponentialSmoothingModel(alpha=0.3),
            _HoltModel(alpha=0.3, beta=0.1),
        ]
        if trend.has_seasonality and trend.seasonality_period >= 2 and n >= 2 * trend.seasonality_period:
            candidates.append(
                _HoltWintersModel(
                    alpha=0.3, beta=0.1, gamma=0.1,
                    period=trend.seasonality_period,
                )
            )
        return candidates

    def _backtest(self, model, values: list[float], test_ratio: float = 0.25):
        n = len(values)
        test_size = max(1, int(n * test_ratio))
        train = values[:n - test_size]
        actual = values[n - test_size:]
        result = model.fit_predict(train, test_size)
        pred = np.array(result.forecast_values[:test_size], dtype=float)
        act = np.array(actual, dtype=float)
        model.mae = float(np.mean(np.abs(pred - act)))
        model.rmse = float(np.sqrt(np.mean((pred - act) ** 2)))
        nonzero = act != 0
        if nonzero.any():
            model.mape = float(np.mean(np.abs((pred[nonzero] - act[nonzero]) / act[nonzero])) * 100)
        if np.mean(act) != 0:
            model.smape = float(
                np.mean(np.abs(pred - act) / (np.abs(pred) + np.abs(act)) * 2) * 100
            )


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class ScenarioEngine:

    def generate_scenarios(
        self,
        base_forecast: list[float],
        trend: TrendAnalysis,
        historical_values: list[float],
    ) -> dict[str, ScenarioResult]:
        base_val = base_forecast[0] if base_forecast else (trend.mean_value if trend else 0)
        avg_growth = trend.avg_growth if trend else 0
        vol = trend.volatility if trend else 0.1

        best_adj = max(avg_growth + vol * 0.5, avg_growth * 1.5, 0.02)
        worst_adj = min(avg_growth - vol * 0.5, avg_growth * 0.5, -0.01)

        base_values = list(base_forecast)
        best_values = self._apply_growth(base_values[0] if base_values else base_val, len(base_values), best_adj)
        worst_values = self._apply_growth(base_values[0] if base_values else base_val, len(base_values), worst_adj)

        return {
            "base": ScenarioResult(
                name="Base Case",
                values=base_values,
                assumptions=[
                    "Current trend continues without major disruption",
                    "Market conditions remain broadly stable",
                    "Historical growth pattern persists",
                ],
                growth_adjustment=avg_growth,
                label="Base Case (Expected)",
            ),
            "best": ScenarioResult(
                name="Best Case",
                values=best_values,
                assumptions=[
                    "Favorable market conditions accelerate growth",
                    "Increased adoption / investment",
                    f"Adjusted growth rate: +{best_adj:.1%} per period",
                ],
                growth_adjustment=best_adj,
                label="Best Case (Optimistic)",
            ),
            "worst": ScenarioResult(
                name="Worst Case",
                values=worst_values,
                assumptions=[
                    "Headwinds slow growth or cause contraction",
                    "Reduced investment or adoption",
                    f"Adjusted growth rate: {worst_adj:.1%} per period",
                ],
                growth_adjustment=worst_adj,
                label="Worst Case (Pessimistic)",
            ),
        }

    def _apply_growth(self, start: float, n: int, rate: float) -> list[float]:
        return [start * (1 + rate) ** i for i in range(n)]


# ═══════════════════════════════════════════════════════════════════════════════
# UNCERTAINTY ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════

class UncertaintyAnalyzer:

    def analyze(
        self,
        forecast_values: list[float],
        trend: TrendAnalysis,
        confidence: float = 0.80,
    ) -> UncertaintyResult:
        n = len(forecast_values)
        vol = trend.volatility if trend and trend.volatility > 0 else 0.05
        z = 1.282 if confidence <= 0.80 else (1.645 if confidence <= 0.90 else 1.96)

        lower, upper = [], []
        for i, val in enumerate(forecast_values):
            spread = val * vol * z * math.sqrt(i + 1)
            lower.append(val - spread)
            upper.append(val + spread)

        return UncertaintyResult(
            lower_bound=lower,
            upper_bound=upper,
            confidence_level=confidence,
            method="Volatility-scaled expanding interval",
        )


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST INSIGHT ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastInsightEngine:

    def generate_insights(
        self,
        trend: TrendAnalysis,
        forecast_output: list[float],
        scenarios: dict[str, ScenarioResult],
        uncertainty: UncertaintyResult,
        n_observations: int,
        model_name: str,
    ) -> list[ForecastInsight]:
        insights = []

        if trend.direction == "growing":
            insights.append(ForecastInsight(
                category="trend", title="Upward Trend Detected",
                description=f"Historical data shows {trend.avg_growth:.1%} average growth per period. "
                            f"The trend is {'strong' if abs(trend.avg_growth) > 0.1 else 'moderate'}.",
                severity="positive",
            ))
        elif trend.direction == "declining":
            insights.append(ForecastInsight(
                category="trend", title="Downward Trend Detected",
                description=f"Historical data shows {trend.avg_growth:.1%} average decline per period.",
                severity="warning",
            ))
        else:
            insights.append(ForecastInsight(
                category="trend", title="Stable Trend",
                description="Historical data shows relatively stable values with minimal directional change.",
                severity="info",
            ))

        if forecast_output:
            projected = forecast_output[-1]
            current = trend.mean_value
            if current > 0:
                change_pct = (projected - current) / current * 100
                insights.append(ForecastInsight(
                    category="forecast", title="Forecast Outlook",
                    description=f"The model projects {model_name} values reaching {_fmt_number(projected)} "
                                f"by the end of the forecast period ({change_pct:+.1f}% from average historical level).",
                    severity="positive" if change_pct > 0 else "warning",
                ))

        if scenarios:
            best_val = scenarios["best"].values[-1] if scenarios.get("best") else 0
            worst_val = scenarios["worst"].values[-1] if scenarios.get("worst") else 0
            if best_val > 0 and worst_val > 0:
                upside = (best_val - worst_val) / worst_val * 100
                insights.append(ForecastInsight(
                    category="scenario", title="Scenario Range",
                    description=f"Best case reaches {_fmt_number(best_val)} vs worst case "
                                f"{_fmt_number(worst_val)} ({upside:.0f}% upside range).",
                    severity="info",
                ))

        if uncertainty:
            for i in [0, -1]:
                lo = uncertainty.lower_bound[i] if i < len(uncertainty.lower_bound) else 0
                hi = uncertainty.upper_bound[i] if i < len(uncertainty.upper_bound) else 0
                if lo > 0 and hi > 0:
                    span = (hi - lo) / ((hi + lo) / 2) * 100
                    insights.append(ForecastInsight(
                        category="uncertainty",
                        title="Prediction Range" if i == 0 else "Long-term Uncertainty",
                        description=(
                            f"Near-term range: {_fmt_number(lo)} to {_fmt_number(hi)} "
                            f"({uncertainty.confidence_level:.0%} confidence)." if i == 0
                            else f"Long-term range widens to {_fmt_number(lo)} to {_fmt_number(hi)} "
                                 f"(span: {span:.0f}%). Forecast becomes less certain over time."
                        ),
                        severity="info",
                    ))

        if trend.volatility > 0.15:
            insights.append(ForecastInsight(
                category="risk", title="High Volatility",
                description=f"Period-to-period variation is {trend.volatility:.1%}, indicating "
                            f"substantial uncertainty in projections.",
                severity="warning",
            ))

        if n_observations < 7:
            insights.append(ForecastInsight(
                category="limitation", title="Limited Historical Data",
                description=f"Only {n_observations} observations available. Forecasts are "
                            f"inherently less reliable with short time series.",
                severity="warning",
            ))

        return insights

    def generate_recommendations(
        self,
        trend: TrendAnalysis,
        scenarios: dict[str, ScenarioResult],
        insights: list[ForecastInsight],
    ) -> list[str]:
        recs = []
        if trend.direction == "growing":
            recs.append("Monitor growth trajectory closely to identify any deceleration signals early.")
            if scenarios.get("worst"):
                recs.append("Prepare contingency plans for the worst-case scenario, including cost management and risk mitigation.")
        elif trend.direction == "declining":
            recs.append("Investigate root causes of the decline and assess whether the trend is reversible.")
            if scenarios.get("best"):
                recs.append("Identify what conditions would be needed to achieve the best-case scenario.")
        else:
            recs.append("Look for emerging catalysts that could shift the current stable trajectory.")

        vol_warnings = [i for i in insights if i.category == "risk" and i.severity == "warning"]
        if vol_warnings:
            recs.append("Given high volatility, avoid making large long-term commitments based solely on point forecasts.")

        if trend.cagr and trend.cagr > 0.1:
            recs.append("Strong historical growth rate warrants scaling preparation to capture upside demand.")

        if not recs:
            recs.append("Continue monitoring the trend and update forecasts as new data becomes available.")

        return recs


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST CITATION MAPPER
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastCitationMapper:

    def map_sources(
        self,
        source_ids: list[int],
        historical_labels: list[str],
        model_name: str,
        assumptions: list[str],
    ) -> dict[str, Any]:
        return {
            "historical_source_ids": source_ids,
            "historical_period": f"{historical_labels[0]}-{historical_labels[-1]}" if historical_labels else "",
            "model": model_name,
            "assumptions_source": "model-generated",
            "forecast_generated_at": datetime.now().isoformat(),
            "note": "Forecast values are model-generated projections, not external source data",
        }


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST VALIDATOR
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastValidator:

    def validate(self, output: ForecastOutput) -> dict[str, Any]:
        issues = []

        if not output.historical_labels:
            issues.append("Missing historical labels")
        if not output.historical_values:
            issues.append("Missing historical values")
        if output.forecast_available:
            if not output.forecast_values:
                issues.append("Forecast marked available but no forecast values")
            if output.forecast_labels and output.forecast_labels[0] <= output.historical_labels[-1]:
                issues.append("Forecast starts before historical period ends")
            if output.forecast_values:
                if any(math.isnan(v) or math.isinf(v) for v in output.forecast_values):
                    issues.append("Forecast contains NaN or Inf values")
                if any(v < 0 for v in output.forecast_values) and all(v >= 0 for v in output.historical_values):
                    issues.append("Forecast contains negative values but historical data is non-negative")
            if not output.model_used:
                issues.append("No model specified")
            if not output.scenarios:
                issues.append("No scenarios generated")
            if not output.assumptions:
                issues.append("No assumptions documented")
            if not output.limitations:
                issues.append("No limitations documented")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "forecast_available": output.forecast_available,
            "n_forecast_points": len(output.forecast_values) if output.forecast_available else 0,
        }


# ═══════════════════════════════════════════════════════════════════════════════
# FORECAST CHART RENDERER
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastChartRenderer:
    COLORS = {
        "actual": "#1F2937",
        "forecast": "#2563EB",
        "base": "#2563EB",
        "best": "#059669",
        "worst": "#DC2626",
        "lower": "#BFDBFE",
        "upper": "#BFDBFE",
    }
    BG = "#FFFFFF"
    TEXT = "#1F2937"
    GRID = "#E5E7EB"
    DPI = 150

    def render_forecast_chart(
        self,
        historical_labels: list[str],
        historical_values: list[float],
        forecast_labels: list[str],
        forecast_values: list[float],
        uncertainty: UncertaintyResult | None = None,
        metric_name: str = "Value",
        model_name: str = "",
    ) -> bytes | None:
        if not HAS_MATPLOTLIB:
            return None
        try:
            fig, ax = plt.subplots(figsize=(10, 5.5), dpi=self.DPI)
            fig.patch.set_facecolor(self.BG)
            ax.set_facecolor(self.BG)

            all_labels = historical_labels + forecast_labels
            all_values = historical_values + forecast_values
            x_actual = list(range(len(historical_values)))
            x_forecast = list(range(len(historical_values), len(all_values)))

            ax.plot(x_actual, historical_values, color=self.COLORS["actual"],
                    linewidth=2.5, marker="o", markersize=5, label="Actual", zorder=5)
            ax.plot(x_forecast, forecast_values, color=self.COLORS["forecast"],
                    linewidth=2.5, linestyle="--", marker="s", markersize=5, label="Forecast", zorder=5)

            if uncertainty and uncertainty.lower_bound:
                lo = [uncertainty.lower_bound[i] if i < len(uncertainty.lower_bound) else forecast_values[i]
                      for i in range(len(forecast_values))]
                hi = [uncertainty.upper_bound[i] if i < len(uncertainty.upper_bound) else forecast_values[i]
                      for i in range(len(forecast_values))]
                ax.fill_between(x_forecast, lo, hi, alpha=0.2, color=self.COLORS["forecast"],
                                label=f"{uncertainty.confidence_level:.0%} Confidence Range", zorder=3)

            for i, val in enumerate(historical_values):
                ax.annotate(_fmt_number(val), (i, val), textcoords="offset points",
                            xytext=(0, 10), ha="center", fontsize=7, color=self.TEXT)
            for i, val in enumerate(forecast_values):
                ax.annotate(_fmt_number(val), (x_forecast[i], val), textcoords="offset points",
                            xytext=(0, 10), ha="center", fontsize=7, color=self.COLORS["forecast"])

            ax.axvline(x=len(historical_values) - 0.5, color="#9CA3AF", linestyle=":", alpha=0.7, zorder=4)
            mid_x = (len(historical_values) - 1 + len(historical_values)) / 2
            ax.text(mid_x, ax.get_ylim()[1] * 0.02 if ax.get_ylim()[1] > 0 else ax.get_ylim()[0] * 0.02,
                    "Forecast →", ha="center", va="bottom", fontsize=9, color="#6B7280", fontstyle="italic")

            all_xticks = list(range(len(all_labels)))
            ax.set_xticks(all_xticks)
            ax.set_xticklabels(all_labels, rotation=45, ha="right", fontsize=8)
            ax.set_title(f"{metric_name} — Historical vs Forecast", fontsize=14, fontweight="bold",
                         color=self.TEXT, pad=15)
            ax.set_ylabel(metric_name, fontsize=10, color=self.TEXT)
            ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color(self.GRID)
            ax.spines["bottom"].set_color(self.GRID)
            ax.yaxis.grid(True, color=self.GRID, linestyle="--", alpha=0.7)
            ax.tick_params(colors=self.TEXT, labelsize=9)

            if model_name:
                fig.text(0.99, 0.01, f"Model: {model_name}", ha="right", va="bottom",
                         fontsize=7, color="#9CA3AF")

            buf = io.BytesIO()
            fig.savefig(buf, format="png", bbox_inches="tight", facecolor=self.BG)
            plt.close(fig)
            buf.seek(0)
            return buf.read()
        except Exception as e:
            logger.exception("Forecast chart render failed: %s", e)
            return None

    def render_scenario_chart(
        self,
        historical_labels: list[str],
        historical_values: list[float],
        forecast_labels: list[str],
        scenarios: dict[str, ScenarioResult],
        metric_name: str = "Value",
    ) -> bytes | None:
        if not HAS_MATPLOTLIB:
            return None
        try:
            fig, ax = plt.subplots(figsize=(10, 5.5), dpi=self.DPI)
            fig.patch.set_facecolor(self.BG)
            ax.set_facecolor(self.BG)

            all_labels = historical_labels + forecast_labels
            x_all = list(range(len(all_labels)))
            x_hist = list(range(len(historical_values)))
            x_fc = list(range(len(historical_values), len(all_labels)))

            ax.plot(x_hist, historical_values, color=self.COLORS["actual"],
                    linewidth=2.5, marker="o", markersize=5, label="Actual", zorder=5)

            styles = {
                "base": (self.COLORS["base"], "--", "s"),
                "best": (self.COLORS["best"], "-.", "^"),
                "worst": (self.COLORS["worst"], ":", "v"),
            }
            for key in ["base", "best", "worst"]:
                sc = scenarios.get(key)
                if sc and sc.values:
                    color, ls, marker = styles.get(key, (self.COLORS["base"], "--", "s"))
                    ax.plot(x_fc, sc.values, color=color, linewidth=2, linestyle=ls,
                            marker=marker, markersize=5, label=sc.label, zorder=4)

            ax.axvline(x=len(historical_values) - 0.5, color="#9CA3AF", linestyle=":", alpha=0.7, zorder=3)
            ax.set_xticks(x_all)
            ax.set_xticklabels(all_labels, rotation=45, ha="right", fontsize=8)
            ax.set_title(f"{metric_name} — Scenario Analysis", fontsize=14, fontweight="bold",
                         color=self.TEXT, pad=15)
            ax.set_ylabel(metric_name, fontsize=10, color=self.TEXT)
            ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_color(self.GRID)
            ax.spines["bottom"].set_color(self.GRID)
            ax.yaxis.grid(True, color=self.GRID, linestyle="--", alpha=0.7)
            ax.tick_params(colors=self.TEXT, labelsize=9)

            fig.text(0.99, 0.01, "Scenarios are assumption-based, not predictions",
                     ha="right", va="bottom", fontsize=7, color="#9CA3AF")

            buf = io.BytesIO()
            fig.savefig(buf, format="png", bbox_inches="tight", facecolor=self.BG)
            plt.close(fig)
            buf.seek(0)
            return buf.read()
        except Exception as e:
            logger.exception("Scenario chart render failed: %s", e)
            return None


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN FORECAST ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

class ForecastEngine:
    """Orchestrates the full forecast pipeline."""

    def __init__(self):
        self.validator = DataValidator()
        self.analyzer = TimeSeriesAnalyzer()
        self.model_selector = ForecastModelSelector()
        self.scenario_engine = ScenarioEngine()
        self.uncertainty_analyzer = UncertaintyAnalyzer()
        self.insight_engine = ForecastInsightEngine()
        self.citation_mapper = ForecastCitationMapper()
        self.qa_validator = ForecastValidator()
        self.chart_renderer = ForecastChartRenderer()

    def run(
        self,
        date_labels: list[str],
        values: list[float],
        metric_name: str = "Value",
        forecast_horizon: int | None = None,
        source_ids: list[int] | None = None,
        confidence_level: float = 0.80,
    ) -> ForecastOutput:
        source_ids = source_ids or []

        validation = self.validator.validate(date_labels, values)
        if not validation.valid:
            return ForecastOutput(
                status="insufficient_data",
                forecast_available=False,
                reason=validation.reason,
            )

        labels = validation.date_labels
        vals = validation.values
        n = len(labels)

        if forecast_horizon is None:
            forecast_horizon = self.validator.suggest_forecast_horizon(n, validation.detected_interval)
        if forecast_horizon == 0:
            return ForecastOutput(
                status="insufficient_data",
                forecast_available=False,
                reason="Insufficient historical data for reliable forecasting.",
                historical_labels=labels,
                historical_values=vals,
                historical_period=f"{labels[0]}-{labels[-1]}",
                limitations=["Too few observations for meaningful forecasting"],
            )

        trend = self.analyzer.analyze(labels, vals, validation.detected_interval)
        model_result = self.model_selector.select_and_forecast(vals, forecast_horizon, trend)

        forecast_labels = self._generate_forecast_labels(labels, forecast_horizon, validation.detected_interval)
        forecast_values = [round(v, 4) for v in model_result.forecast_values]

        scenarios = self.scenario_engine.generate_scenarios(forecast_values, trend, vals)
        uncertainty = self.uncertainty_analyzer.analyze(forecast_values, trend, confidence_level)

        fc_start = labels[-1]
        fc_end = forecast_labels[-1] if forecast_labels else ""
        assumptions = [
            f"Historical period {labels[0]} to {labels[-1]} is representative",
            f"Model: {model_result.model_name}",
            "No structural breaks assumed during forecast period",
        ]
        limitations = []
        if n < 7:
            limitations.append(f"Limited historical data ({n} observations)")
        if trend.volatility > 0.15:
            limitations.append("High historical volatility reduces forecast confidence")
        if model_result.mape and model_result.mape > 20:
            limitations.append(f"Backtest MAPE of {model_result.mape:.1f}% suggests moderate model error")
        limitations.append("Forecasts are model-generated projections, not guarantees")
        limitations.append("External factors not captured by the model may influence outcomes")

        insights = self.insight_engine.generate_insights(
            trend, forecast_values, scenarios, uncertainty, n, model_result.model_name
        )
        recommendations = self.insight_engine.generate_recommendations(trend, scenarios, insights)

        output = ForecastOutput(
            status="success",
            forecast_available=True,
            metric_name=metric_name,
            historical_labels=labels,
            historical_values=vals,
            forecast_labels=forecast_labels,
            forecast_values=forecast_values,
            model_used=model_result.model_name,
            baseline_model="Naive",
            trend=trend,
            scenarios=scenarios,
            uncertainty=uncertainty,
            validation_metrics={
                "mae": model_result.mae,
                "rmse": model_result.rmse,
                "mape": model_result.mape,
                "smape": model_result.smape,
            },
            assumptions=assumptions,
            limitations=limitations,
            insights=insights,
            recommendations=recommendations,
            source_ids=source_ids,
            historical_period=f"{labels[0]}-{labels[-1]}",
            forecast_period=f"{fc_start}-{fc_end}",
        )

        qa = self.qa_validator.validate(output)
        if not qa["passed"]:
            logger.warning("Forecast QA issues: %s", qa["issues"])

        citation_info = self.citation_mapper.map_sources(
            source_ids, labels, model_result.model_name, assumptions
        )
        output.validation_metrics["citation_info"] = citation_info

        return output

    def _generate_forecast_labels(
        self, historical_labels: list[str], horizon: int, interval: str
    ) -> list[str]:
        integers = []
        for lbl in historical_labels:
            m = re.match(r"^\d{4}$", lbl.strip())
            if m:
                integers.append(int(m.group(0)))
            else:
                return [f"T+{i + 1}" for i in range(horizon)]

        if integers:
            last = integers[-1]
            if interval == "quarterly":
                base_year = last
                base_q = 4
                result = []
                q, y = base_q, base_year
                for _ in range(horizon):
                    q += 1
                    if q > 4:
                        q = 1
                        y += 1
                    result.append(f"Q{q} {y}")
                return result
            elif interval == "monthly":
                base_year = last
                result = []
                for i in range(horizon):
                    month = (i % 12) + 1
                    year = base_year + (i // 12) + 1
                    result.append(f"{year}-{month:02d}")
                return result
            else:
                return [str(last + i + 1) for i in range(horizon)]

        return [f"T+{i + 1}" for i in range(horizon)]

    def render_charts(
        self, output: ForecastOutput
    ) -> tuple[bytes | None, bytes | None]:
        if not output.forecast_available:
            return None, None
        forecast_chart = self.chart_renderer.render_forecast_chart(
            output.historical_labels,
            output.historical_values,
            output.forecast_labels,
            output.forecast_values,
            output.uncertainty,
            output.metric_name,
            output.model_used,
        )
        scenario_chart = self.chart_renderer.render_scenario_chart(
            output.historical_labels,
            output.historical_values,
            output.forecast_labels,
            output.scenarios,
            output.metric_name,
        )
        return forecast_chart, scenario_chart

    def build_chart_specs(
        self, output: ForecastOutput
    ) -> list[dict[str, Any]]:
        if not output.forecast_available:
            return []
        specs = []

        all_labels = output.historical_labels + output.forecast_labels
        all_values = output.historical_values + output.forecast_values
        specs.append({
            "chart_type": "line",
            "title": f"{output.metric_name} — Historical vs Forecast ({output.model_used})",
            "x_labels": all_labels,
            "values": all_values,
            "x_axis_label": "Period",
            "y_axis_label": output.metric_name,
            "explanation": f"Forecast using {output.model_used} model. "
                          f"Historical period: {output.historical_period}. "
                          f"Forecast period: {output.forecast_period}.",
        })

        if output.scenarios:
            sc_labels = output.historical_labels + output.forecast_labels
            sc_values = output.historical_values + output.scenarios["base"].values
            specs.append({
                "chart_type": "line",
                "title": f"{output.metric_name} — Scenario Analysis",
                "x_labels": sc_labels,
                "values": sc_values,
                "series": [
                    output.historical_values + output.scenarios["base"].values,
                    output.historical_values + output.scenarios["best"].values,
                    output.historical_values + output.scenarios["worst"].values,
                ],
                "x_axis_label": "Period",
                "y_axis_label": output.metric_name,
                "explanation": "Scenario analysis showing base, best, and worst cases. "
                              "Scenarios are assumption-based projections, not predictions.",
            })

        return specs

    def format_for_report(self, output: ForecastOutput) -> str:
        if not output.forecast_available:
            return f"## Forecast & Scenario Analysis\n\n{output.reason}\n"

        lines = ["## Forecast & Scenario Analysis\n"]

        lines.append(f"**Metric:** {output.metric_name}")
        lines.append(f"**Historical Period:** {output.historical_period}")
        lines.append(f"**Forecast Period:** {output.forecast_period}")
        lines.append(f"**Model Used:** {output.model_used}")
        lines.append(f"**Baseline Model:** {output.baseline_model}\n")

        if output.trend:
            t = output.trend
            lines.append(f"**Trend Direction:** {t.direction.title()}")
            lines.append(f"**Average Growth:** {t.avg_growth:.1%} per period")
            if t.cagr is not None:
                lines.append(f"**CAGR:** {t.cagr:.1%}")
            lines.append(f"**Volatility:** {t.volatility:.1%}\n")

        lines.append("### Forecast Values\n")
        lines.append("| Period | Forecast | Lower Bound | Upper Bound |")
        lines.append("|--------|----------|-------------|-------------|")
        for i, (lbl, val) in enumerate(zip(output.forecast_labels, output.forecast_values)):
            lo = output.uncertainty.lower_bound[i] if output.uncertainty and i < len(output.uncertainty.lower_bound) else ""
            hi = output.uncertainty.upper_bound[i] if output.uncertainty and i < len(output.uncertainty.upper_bound) else ""
            lo_str = _fmt_number(lo) if isinstance(lo, (int, float)) else ""
            hi_str = _fmt_number(hi) if isinstance(hi, (int, float)) else ""
            lines.append(f"| {lbl} | {_fmt_number(val)} | {lo_str} | {hi_str} |")

        lines.append("\n### Scenario Analysis\n")
        for key in ["base", "best", "worst"]:
            sc = output.scenarios.get(key)
            if sc:
                lines.append(f"**{sc.name}:**")
                for lbl, val in zip(output.forecast_labels, sc.values):
                    lines.append(f"  - {lbl}: {_fmt_number(val)}")
                lines.append(f"  Assumptions: {'; '.join(sc.assumptions[:2])}\n")

        if output.insights:
            lines.append("### Key Insights\n")
            for ins in output.insights:
                lines.append(f"- **{ins.title}:** {ins.description}")

        if output.limitations:
            lines.append("\n### Forecast Limitations\n")
            for lim in output.limitations:
                lines.append(f"- {lim}")

        if output.recommendations:
            lines.append("\n### Recommendations\n")
            for rec in output.recommendations:
                lines.append(f"- {rec}")

        return "\n".join(lines)

    def build_ppt_slides(
        self, output: ForecastOutput
    ) -> list[dict[str, Any]]:
        if not output.forecast_available:
            return []

        from app.models.schemas import PresentationSlide

        slides = []
        slide_num = 0

        overview_content = [
            f"Metric: {output.metric_name}",
            f"Model: {output.model_used}",
            f"Period: {output.historical_period} → {output.forecast_period}",
        ]
        if output.trend:
            overview_content.append(f"Trend: {output.trend.direction.title()} ({output.trend.avg_growth:+.1%}/period)")
        overview_content.append(f"Forecast starts: {output.forecast_labels[0] if output.forecast_labels else 'N/A'}")
        slides.append(PresentationSlide(
            slide_number=slide_num, slide_type="forecast_overview",
            title="Forecast Overview", layout="numbered_cards",
            content=overview_content,
            speaker_notes=f"Forecast of {output.metric_name} using {output.model_used} model.",
        ))
        slide_num += 1

        fc_values = [
            f"{lbl}: {_fmt_number(val)}"
            for lbl, val in zip(output.forecast_labels[:6], output.forecast_values[:6])
        ]
        if output.uncertainty:
            fc_values.append(f"Confidence: {output.uncertainty.confidence_level:.0%} range shown")
        slides.append(PresentationSlide(
            slide_number=slide_num, slide_type="forecast_chart",
            title=f"{output.metric_name} — Historical vs Forecast", layout="chart",
            purpose=f"Forecast using {output.model_used}",
            speaker_notes=f"Forecast projections for {output.metric_name}. "
                         "Dashed line shows projected values; shaded area shows uncertainty range.",
        ))
        slide_num += 1

        sc_items = []
        for key in ["base", "best", "worst"]:
            sc = output.scenarios.get(key)
            if sc and sc.values:
                sc_items.append(f"{sc.name}: {_fmt_number(sc.values[-1])} by {output.forecast_labels[-1]}")
        slides.append(PresentationSlide(
            slide_number=slide_num, slide_type="forecast_chart",
            title=f"{output.metric_name} — Scenario Analysis", layout="chart",
            purpose="Base, Best, and Worst case scenarios",
            speaker_notes="Scenario analysis. Scenarios are assumption-based projections, not predictions.",
        ))
        slide_num += 1

        driver_items = []
        if output.insights:
            for ins in output.insights[:4]:
                driver_items.append(f"{ins.title}: {ins.description[:100]}")
        if output.limitations:
            driver_items.append(f"Limitations: {', '.join(output.limitations[:2])}")
        if driver_items:
            slides.append(PresentationSlide(
                slide_number=slide_num, slide_type="forecast_insights",
                title="Forecast Drivers & Risks", layout="numbered_cards",
                content=[f"{i+1}. {item[:100]}" for i, item in enumerate(driver_items)],
                speaker_notes="Key factors influencing the forecast and associated risks.",
            ))
            slide_num += 1

        rec_items = [f"{i+1}. {rec[:100]}" for i, rec in enumerate(output.recommendations[:5])]
        if rec_items:
            slides.append(PresentationSlide(
                slide_number=slide_num, slide_type="forecast_recommendations",
                title="Forecast Recommendations", layout="numbered_cards",
                content=rec_items,
                speaker_notes="Actionable recommendations based on forecast analysis.",
            ))

        return slides


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _fmt_number(val: float | int) -> str:
    if isinstance(val, float):
        if abs(val) >= 1_000_000_000:
            return f"{val / 1_000_000_000:.2f}B"
        if abs(val) >= 1_000_000:
            return f"{val / 1_000_000:.2f}M"
        if abs(val) >= 1_000:
            return f"{val / 1_000:.1f}K"
        if val == int(val):
            return f"{int(val):,}"
        return f"{val:,.2f}"
    return str(val)


import io
