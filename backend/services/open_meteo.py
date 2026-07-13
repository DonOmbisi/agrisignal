from datetime import date, timedelta
from typing import Any

import httpx
import numpy as np

from config.settings import get_settings
from services.cache import get_cache, set_cache


async def fetch_open_meteo_current(lat: float, lon: float) -> dict[str, Any]:
    """Fetch current conditions (humidity, UV, wind) from Open-Meteo Forecast API."""
    cache_key = ("open_meteo_current", round(lat, 4), round(lon, 4), date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "relative_humidity_2m",
            "uv_index",
            "wind_speed_10m",
        ],
        "daily": [
            "weather_code",
            "wind_speed_10m_max",
        ],
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get("https://api.open-meteo.com/v1/forecast", params=params)
        resp.raise_for_status()
        data = resp.json()

    current = data.get("current", {})
    daily = data.get("daily", {})
    result = {
        "humidity": current.get("relative_humidity_2m"),
        "uv_index": current.get("uv_index"),
        "wind": current.get("wind_speed_10m"),
        "daily": {
            "weather_code": daily.get("weather_code", []),
            "wind_speed_10m_max": daily.get("wind_speed_10m_max", []),
            "time": daily.get("time", []),
        }
    }
    return set_cache(cache_key, result, ttl_seconds=600)


async def fetch_open_meteo_baseline(lat: float, lon: float, days: int = 30) -> dict[str, float]:
    """Fetch 30-day historical baseline from Open-Meteo Archive API."""
    cache_key = ("open_meteo_baseline", round(lat, 4), round(lon, 4), days, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    settings = get_settings()
    end_date = date.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=days - 1)

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "windspeed_10m_max",
        ],
        "timezone": "Africa/Nairobi",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(settings["open_meteo_base"], params=params)
        resp.raise_for_status()
        data = resp.json()

    daily = data.get("daily", {})
    rainfall = np.array(daily.get("precipitation_sum") or [0.0])
    temp_max = np.array(daily.get("temperature_2m_max") or [20.0])
    temp_min = np.array(daily.get("temperature_2m_min") or [15.0])
    wind = np.array(daily.get("windspeed_10m_max") or [10.0])

    temp_mean = (temp_max + temp_min) / 2.0

    def safe_stats(arr: np.ndarray) -> tuple[float, float]:
        mean = float(np.nanmean(arr))
        std = float(np.nanstd(arr))
        return mean, max(std, 0.1)

    rainfall_mean, rainfall_std = safe_stats(rainfall)
    temp_mean_val, temp_std = safe_stats(temp_mean)
    wind_mean, wind_std = safe_stats(wind)

    baseline = {
        "rainfall_mean": rainfall_mean,
        "rainfall_std": rainfall_std,
        "temp_mean": temp_mean_val,
        "temp_std": max(temp_std, 0.5),
        "wind_mean": wind_mean,
        "wind_std": max(wind_std, 0.5),
    }
    return set_cache(cache_key, baseline, ttl_seconds=21600)
