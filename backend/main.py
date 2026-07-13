import logging
import asyncio
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.counties import COUNTIES, COUNTY_CROPS
from config.crops import CROPS
from services.region_service import get_regions, get_region_by_name
from config.settings import get_settings
from jobs.scheduler import start_scheduler, stop_scheduler
from services.open_meteo import fetch_open_meteo_baseline, fetch_open_meteo_current
from services.cache import get_cache, set_cache
from services.rate_limiter import RateLimiter, build_rate_limit_rules
from services.risk_model import get_risk_history, run_risk_model
from services.supabase_client import get_supabase
from services.weather_service import (
    analyze_trees,
    get_forecast,
    get_weather_bundle,
    parse_current_from_raw,
    _extract_daily_forecast,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()
rate_limiter = RateLimiter(settings["redis_url"])
rate_limit_rules = build_rate_limit_rules()


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()
    await rate_limiter.close()


app = FastAPI(title="AgriSignal API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings["allowed_origins"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",", 1)[0].strip()

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()

    return request.client.host if request.client else "unknown"


def _rate_limit_rule_for(request: Request):
    path = request.url.path
    method = request.method.upper()

    if method == "OPTIONS" or path == "/health" or not path.startswith("/api/"):
        return None
    if method == "POST" and path == "/api/trees/analyze":
        return rate_limit_rules["trees_analyze"]
    if path in {"/api/dashboard", "/api/risk", "/api/weather/current", "/api/weather/forecast"}:
        return rate_limit_rules["heavy"]
    return rate_limit_rules["default"]


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    rule = _rate_limit_rule_for(request)
    if not rule:
        return await call_next(request)

    key = _client_ip(request)
    result = await rate_limiter.check(key, rule)
    headers = {
        "X-RateLimit-Limit": str(result.limit),
        "X-RateLimit-Remaining": str(result.remaining),
        "X-RateLimit-Reset": str(result.reset_seconds),
    }

    if not result.allowed:
        headers["Retry-After"] = str(result.retry_after)
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Too many requests. Please retry after the rate limit window resets.",
                "retry_after_seconds": result.retry_after,
            },
            headers=headers,
        )

    response = await call_next(request)
    for name, value in headers.items():
        response.headers[name] = value
    return response


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/counties")
async def list_counties():
    """Backward-compatible endpoint that now uses regions table."""
    # Try to fetch from database first
    regions = get_regions(country_code="KE")
    
    if regions:
        return [
            {"name": r["name"], "lat": r["lat"], "lon": r["lon"]}
            for r in regions
        ]
    
    # Fallback to hardcoded config if database not available
    return [
        {"name": name, "lat": coords["lat"], "lon": coords["lon"]}
        for name, coords in COUNTIES.items()
    ]


@app.get("/api/regions")
async def list_regions(country_code: str | None = None):
    """New endpoint for multi-country region support."""
    regions = get_regions(country_code=country_code)
    return regions


@app.get("/api/crops")
async def list_crops():
    return [{"name": name, **config} for name, config in CROPS.items()]


@app.get("/api/weather/current")
async def weather_current(county: str = Query(...)):
    # Try to get region from database first
    region = get_region_by_name(county, country_code="KE")
    if region:
        coords = {"lat": region["lat"], "lon": region["lon"]}
    elif county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    else:
        coords = COUNTIES[county]
    try:
        bundle, open_meteo_current = await asyncio.gather(
            get_weather_bundle(coords["lat"], coords["lon"], days=1),
            fetch_open_meteo_current(coords["lat"], coords["lon"]),
        )
        raw = bundle.get("raw", {})
        current = parse_current_from_raw(raw)
        
        # Merge Open-Meteo data for fields not available in WeatherAI
        if open_meteo_current:
            if current.get("humidity") is None:
                current["humidity"] = open_meteo_current.get("humidity")
            if current.get("uv_index") is None:
                current["uv_index"] = open_meteo_current.get("uv_index")
            # Use Open-Meteo wind if WeatherAI wind is 0 (fallback)
            if current.get("wind") == 0 and open_meteo_current.get("wind"):
                current["wind"] = open_meteo_current.get("wind")
        
        return {
            "county": county,
            "lat": coords["lat"],
            "lon": coords["lon"],
            **current,
            "ai_summary": bundle.get("ai_summary", ""),
        }
    except Exception as e:
        logger.exception("Weather current failed")
        raise HTTPException(502, f"Weather service error: {e}") from e


@app.get("/api/weather/forecast")
async def weather_forecast(county: str = Query(...), days: int = Query(7, ge=1, le=7)):
    # Try to get region from database first
    region = get_region_by_name(county, country_code="KE")
    if region:
        coords = {"lat": region["lat"], "lon": region["lon"]}
    elif county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    else:
        coords = COUNTIES[county]
    try:
        forecast = await get_forecast(coords["lat"], coords["lon"], days=days)
        return forecast
    except Exception as e:
        logger.exception("Weather forecast failed")
        raise HTTPException(502, f"Weather service error: {e}") from e


@app.get("/api/risk")
async def risk(county: str = Query(...), crop: str = Query(...)):
    # Try to get region from database first
    region = get_region_by_name(county, country_code="KE")
    if region:
        coords = {"lat": region["lat"], "lon": region["lon"]}
    elif county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    else:
        coords = COUNTIES[county]
    
    if crop not in CROPS:
        raise HTTPException(404, f"Unknown crop: {crop}")

    cache_key = ("risk", county, crop, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    try:
        bundle, baseline, open_meteo_current = await asyncio.gather(
            get_weather_bundle(coords["lat"], coords["lon"], days=7),
            fetch_open_meteo_baseline(coords["lat"], coords["lon"]),
            fetch_open_meteo_current(coords["lat"], coords["lon"]),
        )
        
        # Merge Open-Meteo daily data into forecast array
        if open_meteo_current and open_meteo_current.get("daily"):
            om_daily = open_meteo_current["daily"]
            om_dates = om_daily.get("time", [])
            om_wind = om_daily.get("wind_speed_10m_max", [])
            om_weather_codes = om_daily.get("weather_code", [])
            
            # Create date lookup for Open-Meteo data
            om_date_map = {}
            for i, om_date in enumerate(om_dates):
                om_date_map[om_date[:10]] = {
                    "wind": om_wind[i] if i < len(om_wind) else None,
                    "weather_code": om_weather_codes[i] if i < len(om_weather_codes) else None,
                }
            
            # Merge into forecast array
            forecast = bundle.get("forecast", [])
            for day in forecast:
                day_date = day.get("date", "")[:10] if day.get("date") else ""
                if day_date in om_date_map:
                    om_data = om_date_map[day_date]
                    # Update wind if WeatherAI wind is 0
                    if day.get("wind_kmh", 0) == 0 and om_data.get("wind"):
                        day["wind_kmh"] = om_data["wind"]
                    # Update condition using WMO code
                    if om_data.get("weather_code") is not None:
                        from services.weather_service import _condition_label
                        day["condition"] = _condition_label(om_data["weather_code"])
        
        # Build merged AI summary using current wind from Open-Meteo
        raw = bundle.get("raw", {})
        current = parse_current_from_raw(raw)
        if open_meteo_current:
            if current.get("wind") == 0 and open_meteo_current.get("wind"):
                current["wind"] = open_meteo_current.get("wind")
        
        ai_summary = f"Current {current.get('temp', '-')} C. "
        if forecast:
            today = forecast[0]
            ai_summary += f"Today: {today.get('temp_min', '-')}-{today.get('temp_max', '-')} C, "
            ai_summary += f"{today.get('rainfall_mm', 0)}mm rain expected, "
            ai_summary += f"max wind {current.get('wind', 0)} km/h."
        
        result = await run_risk_model(
            county, crop, coords["lat"], coords["lon"],
            weather_bundle=bundle, baseline=baseline,
            ai_summary=ai_summary,
        )
        return set_cache(cache_key, result, ttl_seconds=300)
    except Exception as e:
        logger.exception("Risk model failed")
        raise HTTPException(502, f"Risk computation error: {e}") from e


@app.get("/api/risk/history")
async def risk_history(
    county: str = Query(...),
    crop: str = Query(...),
    days: int = Query(30, ge=1, le=90),
):
    # Try to get region from database first
    region = get_region_by_name(county, country_code="KE")
    if not region and county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    
    if crop not in CROPS:
        raise HTTPException(404, f"Unknown crop: {crop}")

    cache_key = ("risk_history", county, crop, days, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    history = await get_risk_history(county, crop, days)
    return set_cache(cache_key, history, ttl_seconds=300)


@app.get("/api/dashboard")
async def dashboard(county: str = Query("Nairobi")):
    # Try to get region from database first
    region = get_region_by_name(county, country_code="KE")
    if region:
        coords = {"lat": region["lat"], "lon": region["lon"]}
    elif county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    else:
        coords = COUNTIES[county]

    cache_key = ("dashboard", county, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    try:
        weather_bundle, baseline, open_meteo_current = await asyncio.gather(
            get_weather_bundle(coords["lat"], coords["lon"], days=7),
            fetch_open_meteo_baseline(coords["lat"], coords["lon"]),
            fetch_open_meteo_current(coords["lat"], coords["lon"]),
        )
        raw = weather_bundle.get("raw", {})
        current = parse_current_from_raw(raw)
        
        # Merge Open-Meteo data for fields not available in WeatherAI
        if open_meteo_current:
            if current.get("humidity") is None:
                current["humidity"] = open_meteo_current.get("humidity")
            if current.get("uv_index") is None:
                current["uv_index"] = open_meteo_current.get("uv_index")
            # Use Open-Meteo wind if WeatherAI wind is 0 (fallback)
            if current.get("wind") == 0 and open_meteo_current.get("wind"):
                current["wind"] = open_meteo_current.get("wind")
        
        forecast = weather_bundle["forecast"] or _extract_daily_forecast(raw, 7)
        
        # Merge Open-Meteo daily data into forecast array
        if open_meteo_current and open_meteo_current.get("daily"):
            om_daily = open_meteo_current["daily"]
            om_dates = om_daily.get("time", [])
            om_wind = om_daily.get("wind_speed_10m_max", [])
            om_weather_codes = om_daily.get("weather_code", [])
            
            # Create date lookup for Open-Meteo data
            om_date_map = {}
            for i, om_date in enumerate(om_dates):
                om_date_map[om_date[:10]] = {
                    "wind": om_wind[i] if i < len(om_wind) else None,
                    "weather_code": om_weather_codes[i] if i < len(om_weather_codes) else None,
                }
            
            # Merge into forecast array
            for day in forecast:
                day_date = day.get("date", "")[:10] if day.get("date") else ""
                if day_date in om_date_map:
                    om_data = om_date_map[day_date]
                    # Update wind if WeatherAI wind is 0
                    if day.get("wind_kmh", 0) == 0 and om_data.get("wind"):
                        day["wind_kmh"] = om_data["wind"]
                    # Update condition using WMO code
                    if om_data.get("weather_code") is not None:
                        from services.weather_service import _condition_label
                        day["condition"] = _condition_label(om_data["weather_code"])
        
        # Build AI summary using merged current values
        ai_summary = f"Current {current.get('temp', '-')} C. "
        if forecast:
            today = forecast[0]
            ai_summary += f"Today: {today.get('temp_min', '-')}-{today.get('temp_max', '-')} C, "
            ai_summary += f"{today.get('rainfall_mm', 0)}mm rain expected, "
            ai_summary += f"max wind {current.get('wind', 0)} km/h."
        
        weather = {
            "county": county,
            "lat": coords["lat"],
            "lon": coords["lon"],
            **current,
            "ai_summary": ai_summary,
            "forecast": forecast,
        }

        crop_risks = []
        for crop_name in CROPS:
            try:
                result = await run_risk_model(
                    county,
                    crop_name,
                    coords["lat"],
                    coords["lon"],
                    store=False,
                    weather_bundle=weather_bundle,
                    baseline=baseline,
                    use_regression=False,
                )
                crop_risks.append(
                    {
                        "crop": crop_name,
                        "supply_risk": result["current"]["supply_risk"],
                        "logistics_risk": result["current"]["logistics_risk"],
                        "price_signal": result["current"]["price_signal"],
                        "price_signal_label": result["current"]["price_signal_label"],
                        "confidence": result["current"]["confidence"],
                        "price_data_source": result.get("price_data_source", "synthetic_demo"),
                    }
                )
            except Exception as e:
                logger.warning("Dashboard risk skip %s: %s", crop_name, e)

        crop_risks.sort(key=lambda x: x["supply_risk"], reverse=True)
        return set_cache(
            cache_key,
            {"weather": weather, "crop_risks": crop_risks},
            ttl_seconds=300,
        )
    except Exception as e:
        logger.exception("Dashboard failed")
        raise HTTPException(502, f"Dashboard error: {e}") from e


@app.post("/api/trees/analyze")
async def trees_analyze(
    image: UploadFile = File(...),
    farmerId: Optional[str] = Form(None),
    county: Optional[str] = Form(None),
    landAcres: Optional[float] = Form(None),
    cropType: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
):
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if image.content_type and image.content_type not in allowed:
        raise HTTPException(400, "Invalid image type. Use JPEG, PNG, or WEBP.")

    content = await image.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(400, "Image exceeds 20MB limit.")

    try:
        result = await analyze_trees(
            content,
            image.filename or "upload.jpg",
            content_type=image.content_type,
            farmer_id=farmerId,
            county=county,
            land_acres=landAcres,
            crop_type=cropType,
            notes=notes,
        )
    except Exception as e:
        logger.exception("Tree analysis failed")
        raise HTTPException(502, f"Tree analysis error: {e}") from e

    health = result.get("tree_health") or {}
    healthy = health.get("healthy", 0)
    needs_care = health.get("needs_care", 0)
    needs_replacement = health.get("needs_replacement", 0)
    total = result.get("total_tree_count") or (healthy + needs_care + needs_replacement)

    if total > 0:
        needs_care_pct = needs_care / total * 100
        needs_replacement_pct = needs_replacement / total * 100
        yield_impact = -(needs_care_pct * 0.15 + needs_replacement_pct * 0.40)
    else:
        yield_impact = 0.0

    result["yield_impact_pct"] = round(yield_impact, 2)

    client = get_supabase()
    if client:
        row = {
            "analysis_id": result.get("analysis_id", ""),
            "farmer_id": farmerId,
            "county": county,
            "crop_type": cropType,
            "land_acres": landAcres,
            "total_tree_count": result.get("total_tree_count"),
            "density_per_acre": result.get("tree_density_per_acre"),
            "canopy_coverage_pct": result.get("canopy_coverage_pct"),
            "healthy_count": healthy,
            "needs_care_count": needs_care,
            "needs_replacement_count": needs_replacement,
            "confidence_score": result.get("confidence_score"),
            "observations": result.get("observations"),
            "recommendations": result.get("recommendations"),
            "original_image_url": result.get("original_image_url"),
            "overlay_image_url": result.get("overlay_image_url"),
            "yield_impact_pct": yield_impact,
        }
        try:
            client.table("tree_analyses").upsert(row, on_conflict="analysis_id").execute()
        except Exception as e:
            logger.warning("Failed to store tree analysis: %s", e)

    return result


@app.get("/api/trees/history")
async def trees_history(
    county: Optional[str] = Query(None),
    farmerId: Optional[str] = Query(None),
):
    client = get_supabase()
    if not client:
        return []

    query = client.table("tree_analyses").select("*").order("created_at", desc=True)
    if county:
        query = query.eq("county", county)
    if farmerId:
        query = query.eq("farmer_id", farmerId)

    result = query.limit(50).execute()
    return result.data or []
