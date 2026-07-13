import mimetypes
from typing import Any

import httpx

from config.settings import get_settings
from services.cache import get_cache, set_cache

HTTP_TIMEOUT = 90.0


def _auth_headers() -> dict[str, str]:
    settings = get_settings()
    return {"Authorization": f"Bearer {settings['weatherai_key']}"}


def _condition_label(code: Any) -> str:
    """Convert WMO weather code to human-readable label."""
    if code is None:
        return "Unknown"
    
    # WMO Weather Interpretation Codes (WMO code 0, 1, 2, 3, 45, 48, 51-67, 71-77, 80-82, 85-86, 95-99)
    labels = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snow fall",
        73: "Moderate snow fall",
        75: "Heavy snow fall",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    
    # Handle both int and string codes
    try:
        code_int = int(code)
        return labels.get(code_int, f"Code {code}")
    except (ValueError, TypeError):
        return f"Code {code}"


def _extract_daily_forecast(data: dict[str, Any], days: int = 7) -> list[dict[str, Any]]:
    """Normalize WeatherAI response into daily forecast objects."""
    forecast: list[dict[str, Any]] = []

    daily = data.get("daily") or data.get("forecast", {}).get("daily") or []
    if isinstance(daily, list) and daily:
        for day in daily[:days]:
            if isinstance(day, dict):
                forecast.append(
                    {
                        "date": day.get("date") or day.get("day") or "",
                        "temp_max": float(day.get("temp_max") or day.get("temperature_max") or 0),
                        "temp_min": float(day.get("temp_min") or day.get("temperature_min") or 0),
                        "rainfall_mm": float(
                            day.get("precipitation_sum")
                            or day.get("rainfall_mm")
                            or day.get("precipitation")
                            or 0
                        ),
                        "wind_kmh": float(
                            day.get("wind_max")
                            or day.get("wind_kmh")
                            or day.get("wind_speed")
                            or 0
                        ),
                        "condition": (
                            day.get("condition")
                            or _condition_label(day.get("condition_code"))
                        ),
                    }
                )

    if not forecast:
        fc = data.get("forecast") or {}
        dates = fc.get("dates") or fc.get("time") or []
        temps_max = fc.get("temp_max") or fc.get("temperature_2m_max") or []
        temps_min = fc.get("temp_min") or fc.get("temperature_2m_min") or []
        precip = fc.get("precipitation") or fc.get("rainfall") or []
        wind = fc.get("wind_speed") or fc.get("windspeed") or []
        conditions = fc.get("conditions") or fc.get("weather_code") or []

        for i in range(min(days, len(dates) if dates else 0)):
            forecast.append(
                {
                    "date": dates[i] if i < len(dates) else "",
                    "temp_max": float(temps_max[i]) if i < len(temps_max) else 0,
                    "temp_min": float(temps_min[i]) if i < len(temps_min) else 0,
                    "rainfall_mm": float(precip[i]) if i < len(precip) else 0,
                    "wind_kmh": float(wind[i]) if i < len(wind) else 0,
                    "condition": str(conditions[i]) if i < len(conditions) else "Unknown",
                }
            )

    return forecast


def _extract_hourly(data: dict[str, Any], days: int = 7) -> list[dict[str, Any]]:
    hourly: list[dict[str, Any]] = []
    raw = data.get("hourly") or data.get("forecast", {}).get("hourly") or []

    if isinstance(raw, list):
        for h in raw:
            if isinstance(h, dict):
                precip_prob = float(h.get("precipitation_probability") or 0)
                precip_mm = float(
                    h.get("precipitation")
                    or h.get("precip_mm")
                    or h.get("rain")
                    or precip_prob / 10.0
                )
                wind = float(h.get("wind_speed") or h.get("wind_kmh") or 0)
                gust = float(h.get("wind_gust") or 0)
                hourly.append(
                    {
                        "time": h.get("time") or h.get("datetime") or "",
                        "precip_mm": precip_mm,
                        "wind_kmh": max(wind, gust),
                    }
                )

    if not hourly:
        fc = data.get("forecast") or {}
        times = fc.get("hourly_time") or fc.get("hourly", {}).get("time") or []
        precip = fc.get("hourly_precip") or fc.get("hourly", {}).get("precipitation") or []
        wind = fc.get("hourly_wind") or fc.get("hourly", {}).get("wind_speed") or []
        max_hours = days * 24
        for i in range(min(max_hours, len(times) if times else 0)):
            hourly.append(
                {
                    "time": times[i],
                    "precip_mm": float(precip[i]) if i < len(precip) else 0,
                    "wind_kmh": float(wind[i]) if i < len(wind) else 0,
                }
            )

    return hourly


async def fetch_weather(
    lat: float, lon: float, days: int = 7, ai: bool = True
) -> dict[str, Any]:
    settings = get_settings()
    params: dict[str, Any] = {
        "lat": lat,
        "lon": lon,
        "days": days,
        "units": "metric",
        "ai": str(ai).lower(),
    }
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(
            f"{settings['weatherai_base']}/v1/weather",
            params=params,
            headers=_auth_headers(),
        )
        resp.raise_for_status()
        return resp.json()


async def fetch_hourly(lat: float, lon: float, days: int = 7) -> dict[str, Any]:
    settings = get_settings()
    params = {"lat": lat, "lon": lon, "days": days, "units": "metric", "ai": "false"}
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        resp = await client.get(
            f"{settings['weatherai_base']}/v1/hourly",
            params=params,
            headers=_auth_headers(),
        )
        resp.raise_for_status()
        return resp.json()


async def get_current_weather(lat: float, lon: float) -> dict[str, Any]:
    data = await fetch_weather(lat, lon, days=1, ai=True)
    current = data.get("current") or data.get("now") or data

    return {
        "temp": float(
            current.get("temp")
            or current.get("temperature")
            or current.get("temp_c")
            or 0
        ),
        "humidity": float(current.get("humidity") or current.get("humidity_pct") or 0),
        "wind": float(
            current.get("wind")
            or current.get("wind_speed")
            or current.get("wind_kmh")
            or 0
        ),
        "condition": current.get("condition")
        or current.get("description")
        or current.get("weather")
        or "Unknown",
        "rainfall_today": float(
            current.get("rainfall_today")
            or current.get("precipitation")
            or current.get("rain")
            or 0
        ),
        "uv_index": float(current.get("uv_index") or current.get("uv") or 0),
        "ai_summary": data.get("ai_summary")
        or data.get("summary")
        or data.get("ai", {}).get("summary")
        or "",
        "raw": data,
    }


def parse_current_from_raw(data: dict[str, Any]) -> dict[str, Any]:
    current = data.get("current") or data.get("now") or {}
    hourly = data.get("hourly") or []
    h0 = hourly[0] if hourly else {}
    daily = data.get("daily") or []
    d0 = daily[0] if daily else {}

    return {
        "temp": float(current.get("temperature") or current.get("temp") or 0),
        "humidity": None,  # Not available in WeatherAI, will be sourced from Open-Meteo
        "wind": float(current.get("windspeed") or current.get("wind_speed") or current.get("wind") or 0),
        "condition": _condition_label(current.get("weathercode"))
        if current.get("weathercode") is not None
        else str(current.get("condition") or "Unknown"),
        "rainfall_today": float(
            d0.get("precipitation") or current.get("precipitation") or 0
        ),
        "uv_index": None,  # Not available in WeatherAI, will be sourced from Open-Meteo
    }


def _build_ai_summary(data: dict[str, Any]) -> str:
    explicit = (
        data.get("ai_summary")
        or data.get("summary")
        or (data.get("ai") or {}).get("summary")
        or ""
    )
    if explicit:
        return explicit

    daily = data.get("daily") or []
    current = data.get("current") or {}
    if daily:
        today = daily[0]
        return (
            f"Current {current.get('temperature', '-')} C. "
            f"Today: {today.get('temp_min')}-{today.get('temp_max')} C, "
            f"{today.get('precipitation_sum', 0)}mm rain expected, "
            f"max wind {today.get('wind_max', 0)} km/h."
        )
    return ""


async def get_weather_bundle(lat: float, lon: float, days: int = 7) -> dict[str, Any]:
    """Single WeatherAI call returning forecast, hourly, current, and AI summary."""
    cache_key = ("weather_bundle", round(lat, 4), round(lon, 4), days)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    data = await fetch_weather(lat, lon, days=days, ai=True)
    bundle = {
        "forecast": _extract_daily_forecast(data, days),
        "hourly": _extract_hourly(data, days),
        "ai_summary": _build_ai_summary(data),
        "raw": data,
    }
    return set_cache(cache_key, bundle, ttl_seconds=300)


async def get_forecast(lat: float, lon: float, days: int = 7) -> list[dict[str, Any]]:
    data = await fetch_weather(lat, lon, days=days, ai=False)
    return _extract_daily_forecast(data, days)


async def get_hourly_data(lat: float, lon: float, days: int = 7) -> list[dict[str, Any]]:
    data = await fetch_hourly(lat, lon, days=days)
    return _extract_hourly(data, days)


async def analyze_trees(
    image_bytes: bytes,
    filename: str,
    content_type: str | None = None,
    farmer_id: str | None = None,
    county: str | None = None,
    land_acres: float | None = None,
    crop_type: str | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    image_content_type = content_type or mimetypes.guess_type(filename)[0] or "image/jpeg"
    files = {"image": (filename, image_bytes, image_content_type)}
    form: dict[str, str] = {}
    if farmer_id:
        form["farmerId"] = farmer_id
    if county:
        form["county"] = county
    if land_acres is not None:
        form["landAcres"] = str(land_acres)
    if crop_type:
        form["notes"] = f"Crop: {crop_type}. {notes or ''}".strip()
    elif notes:
        form["notes"] = notes

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{settings['weatherai_base']}/v1/trees/analyze",
            files=files,
            data=form,
            headers=_auth_headers(),
        )
        resp.raise_for_status()
        return resp.json()
