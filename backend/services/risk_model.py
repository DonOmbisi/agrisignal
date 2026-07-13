import logging
from datetime import date, datetime, timezone
from typing import Any

import numpy as np

from config.crops import CROPS
from services.cache import get_cache, set_cache
from services.open_meteo import fetch_open_meteo_baseline
from services.supabase_client import get_supabase
from services.weather_service import get_weather_bundle
from services.region_service import get_crop_sensitivity, get_region_by_name

logger = logging.getLogger(__name__)


def clamp_z(z: float) -> float:
    return max(-3.0, min(3.0, z))


def z_to_score(z: float) -> float:
    return ((clamp_z(z) + 3.0) / 6.0) * 100.0


def price_signal_label(signal: float) -> str:
    if signal > 0.5:
        return "Strong upward pressure - supply disruption risk"
    if signal > 0.2:
        return "Moderate upward pressure - monitor supply"
    if signal >= -0.2:
        return "Neutral - stable market conditions"
    if signal >= -0.5:
        return "Mild downward pressure - favorable season"
    return "Strong downward pressure - bumper season likely"


def compute_factor_scores(
    forecast_day: dict[str, Any],
    baseline: dict[str, float],
    crop_config: dict[str, Any],
) -> dict[str, float]:
    rainfall = forecast_day["rainfall_mm"]
    temp_max = forecast_day["temp_max"]
    temp_min = forecast_day["temp_min"]
    wind = forecast_day["wind_kmh"]

    drought_z = (baseline["rainfall_mean"] - rainfall) / baseline["rainfall_std"]

    temp_mean_forecast = (temp_max + temp_min) / 2.0
    temp_center = (crop_config["temp_min"] + crop_config["temp_max"]) / 2.0
    temp_deviation = abs(temp_mean_forecast - temp_center)
    temp_z = (temp_deviation - baseline["temp_std"]) / baseline["temp_std"]

    wind_z = (wind - baseline["wind_mean"]) / baseline["wind_std"]

    flood_z = (rainfall - crop_config["flood_threshold_mm"]) / baseline["rainfall_std"]

    return {
        "drought_z": clamp_z(drought_z),
        "temp_z": clamp_z(temp_z),
        "wind_z": clamp_z(wind_z),
        "flood_z": clamp_z(flood_z),
        "drought_score": z_to_score(drought_z),
        "temp_score": z_to_score(temp_z),
        "wind_score": z_to_score(wind_z),
        "flood_score": z_to_score(flood_z),
    }


def compute_sri(factors: dict[str, float], weights: dict[str, float]) -> float:
    """Compute SRI using provided weights (from climate zone or fallback)."""
    return (
        weights["drought"] * factors["drought_score"]
        + weights["temp"] * factors["temp_score"]
        + weights["wind"] * factors["wind_score"]
        + weights["flood"] * factors["flood_score"]
    )


def get_crop_weights(crop: str, county: str) -> dict[str, float]:
    """
    Get crop sensitivity weights, preferring climate zone-specific weights.
    
    Args:
        crop: Crop name
        county: County/region name
    
    Returns:
        Dictionary with drought, temp, wind, flood weights
    """
    # Try to get climate zone-specific weights from database
    region = get_region_by_name(county, country_code="KE")
    if region and region.get("climate_zone"):
        climate_weights = get_crop_sensitivity(crop, region["climate_zone"])
        if climate_weights:
            return climate_weights
    
    # Fallback to hardcoded config
    if crop in CROPS:
        return CROPS[crop]["weights"]
    
    # Default weights if crop not found
    return {"drought": 0.25, "temp": 0.40, "wind": 0.15, "flood": 0.20}


def compute_lri_for_day(hourly_slice: list[dict[str, Any]]) -> float:
    if not hourly_slice:
        return 0.0
    max_precip = max(h["precip_mm"] for h in hourly_slice)
    max_wind = max(h["wind_kmh"] for h in hourly_slice)
    precip_score = min((max_precip / 10.0) * 100.0, 100.0)
    wind_score = min((max_wind / 60.0) * 100.0, 100.0)
    return 0.6 * precip_score + 0.4 * wind_score


def group_hourly_by_day(hourly: list[dict[str, Any]], forecast_dates: list[str]) -> list[list[dict]]:
    if not hourly or not forecast_dates:
        return [[] for _ in forecast_dates]

    groups: list[list[dict]] = [[] for _ in forecast_dates]
    for h in hourly:
        time_str = h.get("time", "")
        day_key = time_str[:10] if len(time_str) >= 10 else ""
        for i, fd in enumerate(forecast_dates):
            fd_key = fd[:10] if len(fd) >= 10 else fd
            if day_key == fd_key or (not day_key and i == 0):
                groups[i].append(h)
                break
    return groups


def get_regression_coefficients(crop: str) -> dict[str, float] | None:
    cache_key = ("regression_coefficients", crop)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    client = get_supabase()
    if not client:
        return None
    result = (
        client.table("regression_coefficients")
        .select("*")
        .eq("crop", crop)
        .limit(1)
        .execute()
    )
    if result.data:
        row = result.data[0]
        coeffs = {
            "beta_0": row["beta_0"],
            "beta_sri": row["beta_sri"],
            "beta_sri_lag1": row["beta_sri_lag1"],
            "r_squared": row["r_squared"],
        }
        return set_cache(cache_key, coeffs, ttl_seconds=3600)
    return None


def get_validation_metrics(county: str, crop: str) -> dict[str, Any] | None:
    """Fetch walk-forward validation metrics for a county-crop pair."""
    cache_key = ("validation_metrics", county, crop)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    client = get_supabase()
    if not client:
        return None
    
    result = (
        client.table("regression_validation_metrics")
        .select("*")
        .eq("county", county)
        .eq("crop", crop)
        .order("fitted_at", desc=True)
        .limit(1)
        .execute()
    )
    
    if result.data:
        row = result.data[0]
        metrics = {
            "directional_hit_rate": row["directional_hit_rate"],
            "out_of_sample_r2": row["out_of_sample_r2"],
            "mae": row["mae"],
            "n_folds": row["n_folds"],
            "is_reliable": row["is_reliable"],
            "used_pooled_model": row["used_pooled_model"],
        }
        return set_cache(cache_key, metrics, ttl_seconds=3600)
    return None


def get_price_data_source(commodity: str) -> str:
    """
    Fetch the most recent price data source for a commodity.
    
    Returns:
        Source label: 'world_bank_pink_sheet', 'kenyan_domestic', or 'synthetic_demo'
    """
    client = get_supabase()
    if not client:
        return "synthetic_demo"
    
    try:
        result = (
            client.table("commodity_prices")
            .select("source")
            .eq("commodity", commodity)
            .order("price_date", desc=True)
            .limit(1)
            .execute()
        )
        
        if result.data and result.data[0]:
            return result.data[0].get("source", "synthetic_demo")
    except Exception:
        pass
    
    return "synthetic_demo"


def compute_price_signal(
    sri_today: float, sri_yesterday: float, crop: str, county: str = ""
) -> tuple[float, float, dict[str, Any], str]:
    """
    Compute price signal with validation metrics.
    
    Returns:
        (signal, confidence, validation_metrics_dict, price_data_source)
        confidence is directional_hit_rate if available, else fallback
        price_data_source indicates the origin of price data used
    """
    coeffs = get_regression_coefficients(crop)
    validation_metrics = get_validation_metrics(county, crop) if county else None
    
    # Fetch price data source
    price_data_source = get_price_data_source(crop.lower())
    
    if coeffs:
        signal = (
            coeffs["beta_0"]
            + coeffs["beta_sri"] * sri_today
            + coeffs["beta_sri_lag1"] * sri_yesterday
        )
        signal = max(-1.0, min(1.0, signal))
        
        # Override is_reliable for synthetic_demo data
        if validation_metrics and price_data_source == "synthetic_demo":
            validation_metrics["is_reliable"] = False
            validation_metrics["synthetic_data_override"] = True
        
        # Use validation metrics if available and reliable
        if validation_metrics and validation_metrics["is_reliable"]:
            confidence = validation_metrics["directional_hit_rate"] or 0.40
        else:
            confidence = coeffs["r_squared"]
        
        return signal, confidence, validation_metrics or {}, price_data_source
    
    proxy = (sri_today - 50.0) / 50.0
    return max(-1.0, min(1.0, proxy)), 0.40, {}, price_data_source


def get_previous_supply_risk(
    county: str, crop: str, before_score_date: str
) -> float | None:
    cache_key = ("previous_supply_risk", county, crop, before_score_date)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    client = get_supabase()
    if not client:
        return None

    try:
        result = (
            client.table("risk_scores")
            .select("supply_risk")
            .eq("county", county)
            .eq("crop", crop)
            .lt("score_date", before_score_date)
            .order("score_date", desc=True)
            .limit(1)
            .execute()
        )
    except Exception as e:
        logger.warning("Failed to fetch lagged SRI for %s / %s: %s", county, crop, e)
        return None

    if result.data:
        value = result.data[0].get("supply_risk")
        previous = float(value) if value is not None else None
        if previous is not None:
            return set_cache(cache_key, previous, ttl_seconds=300)
        return None
    return None


async def run_risk_model(
    county: str,
    crop: str,
    lat: float,
    lon: float,
    store: bool = True,
    weather_bundle: dict[str, Any] | None = None,
    baseline: dict[str, float] | None = None,
    ai_summary: str = "",
    use_regression: bool = True,
) -> dict[str, Any]:
    if crop not in CROPS:
        raise ValueError(f"Unknown crop: {crop}")

    crop_config = CROPS[crop]
    weights = get_crop_weights(crop, county)
    
    if baseline is None:
        baseline = await fetch_open_meteo_baseline(lat, lon)

    if weather_bundle is None:
        weather_bundle = await get_weather_bundle(lat, lon, days=7)

    forecast = weather_bundle["forecast"]
    hourly = weather_bundle["hourly"]
    summary = ai_summary or weather_bundle.get("ai_summary", "")

    if not forecast:
        from services.weather_service import _extract_daily_forecast

        forecast = _extract_daily_forecast(weather_bundle.get("raw", {}), 7)

    forecast_dates = [d["date"] for d in forecast]
    hourly_groups = group_hourly_by_day(hourly, forecast_dates)

    trend: list[dict[str, Any]] = []
    sri_series: list[float] = []
    lri_series: list[float] = []

    for i, day in enumerate(forecast):
        factors = compute_factor_scores(day, baseline, crop_config)
        sri = compute_sri(factors, weights)
        lri = compute_lri_for_day(hourly_groups[i] if i < len(hourly_groups) else [])
        sri_series.append(sri)
        lri_series.append(lri)

        price_proxy = max(-1.0, min(1.0, (sri - 50.0) / 50.0))
        trend.append(
            {
                "date": day["date"],
                "supply_risk": round(sri, 1),
                "logistics_risk": round(lri, 1),
                "price_signal_proxy": round(price_proxy, 3),
                "drought_zscore": round(factors["drought_z"], 2),
                "temp_zscore": round(factors["temp_z"], 2),
                "wind_zscore": round(factors["wind_z"], 2),
            }
        )

    sri_today = sri_series[0] if sri_series else 50.0
    today_score_date = forecast[0]["date"][:10] if forecast and forecast[0]["date"] else date.today().isoformat()
    lri_today = lri_series[0] if lri_series else 0.0
    if use_regression:
        sri_yesterday = get_previous_supply_risk(county, crop, today_score_date) or sri_today
        price_signal, confidence, validation_metrics, price_data_source = compute_price_signal(sri_today, sri_yesterday, crop, county)
    else:
        price_signal = max(-1.0, min(1.0, (sri_today - 50.0) / 50.0))
        confidence = 0.40
        validation_metrics = {}
        price_data_source = get_price_data_source(crop.lower())

    today_factors = compute_factor_scores(forecast[0], baseline, crop_config) if forecast else {}

    computed_at = datetime.now(timezone.utc).isoformat()

    if store:
        await _store_risk_scores(county, crop, trend, price_signal, confidence, today_factors)

    analyst_note = (
        f"{crop} supply outlook for {county}: SRI {sri_today:.0f}/100. "
        f"{price_signal_label(price_signal)}. {summary}"
    ).strip()

    return {
        "county": county,
        "crop": crop,
        "computed_at": computed_at,
        "current": {
            "supply_risk": round(sri_today, 1),
            "logistics_risk": round(lri_today, 1),
            "price_signal": round(price_signal, 3),
            "price_signal_label": price_signal_label(price_signal),
            "confidence": round(confidence, 2),
            "drought_zscore": round(today_factors.get("drought_z", 0), 2),
            "temp_zscore": round(today_factors.get("temp_z", 0), 2),
            "wind_zscore": round(today_factors.get("wind_z", 0), 2),
            "validation_metrics": validation_metrics,
        },
        "trend": trend,
        "analyst_note": analyst_note,
        "price_data_source": price_data_source,
    }


async def _store_risk_scores(
    county: str,
    crop: str,
    trend: list[dict[str, Any]],
    price_signal: float,
    confidence: float,
    today_factors: dict[str, float],
) -> None:
    client = get_supabase()
    if not client:
        return

    for i, day in enumerate(trend):
        score_date = day["date"][:10] if day["date"] else date.today().isoformat()
        ps = price_signal if i == 0 else day["price_signal_proxy"]
        conf = confidence if i == 0 else 0.40
        row = {
            "score_date": score_date,
            "county": county,
            "crop": crop,
            "supply_risk": day["supply_risk"],
            "logistics_risk": day["logistics_risk"],
            "price_signal": ps,
            "drought_zscore": day.get("drought_zscore", today_factors.get("drought_z", 0)),
            "temp_zscore": day.get("temp_zscore", today_factors.get("temp_z", 0)),
            "wind_zscore": day.get("wind_zscore", today_factors.get("wind_z", 0)),
            "confidence": conf,
        }
        client.table("risk_scores").upsert(row, on_conflict="score_date,county,crop").execute()


async def get_risk_history(
    county: str, crop: str, days: int = 30
) -> list[dict[str, Any]]:
    client = get_supabase()
    if not client:
        return []

    from datetime import timedelta

    start = (date.today() - timedelta(days=days)).isoformat()
    result = (
        client.table("risk_scores")
        .select("score_date, supply_risk, logistics_risk, price_signal")
        .eq("county", county)
        .eq("crop", crop)
        .gte("score_date", start)
        .order("score_date")
        .execute()
    )
    return [
        {
            "date": row["score_date"],
            "supply_risk": row["supply_risk"],
            "logistics_risk": row["logistics_risk"],
            "price_signal": row["price_signal"],
        }
        for row in (result.data or [])
    ]
