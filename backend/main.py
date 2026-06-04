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
from config.settings import get_settings
from jobs.scheduler import start_scheduler, stop_scheduler
from services.open_meteo import fetch_open_meteo_baseline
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
    return [
        {"name": name, "lat": coords["lat"], "lon": coords["lon"]}
        for name, coords in COUNTIES.items()
    ]


@app.get("/api/crops")
async def list_crops():
    return [{"name": name, **config} for name, config in CROPS.items()]


@app.get("/api/weather/current")
async def weather_current(county: str = Query(...)):
    if county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    coords = COUNTIES[county]
    try:
        bundle = await get_weather_bundle(coords["lat"], coords["lon"], days=1)
        raw = bundle.get("raw", {})
        current = parse_current_from_raw(raw)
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
    if county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    coords = COUNTIES[county]
    try:
        forecast = await get_forecast(coords["lat"], coords["lon"], days=days)
        return forecast
    except Exception as e:
        logger.exception("Weather forecast failed")
        raise HTTPException(502, f"Weather service error: {e}") from e


@app.get("/api/risk")
async def risk(county: str = Query(...), crop: str = Query(...)):
    if county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")
    if crop not in CROPS:
        raise HTTPException(404, f"Unknown crop: {crop}")

    cache_key = ("risk", county, crop, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    coords = COUNTIES[county]
    try:
        bundle, baseline = await asyncio.gather(
            get_weather_bundle(coords["lat"], coords["lon"], days=7),
            fetch_open_meteo_baseline(coords["lat"], coords["lon"]),
        )
        result = await run_risk_model(
            county, crop, coords["lat"], coords["lon"],
            weather_bundle=bundle, baseline=baseline,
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
    if county not in COUNTIES:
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
    if county not in COUNTIES:
        raise HTTPException(404, f"Unknown county: {county}")

    cache_key = ("dashboard", county, date.today().isoformat())
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    coords = COUNTIES[county]
    try:
        weather_bundle, baseline = await asyncio.gather(
            get_weather_bundle(coords["lat"], coords["lon"], days=7),
            fetch_open_meteo_baseline(coords["lat"], coords["lon"]),
        )
        raw = weather_bundle.get("raw", {})
        current = parse_current_from_raw(raw)
        forecast = weather_bundle["forecast"] or _extract_daily_forecast(raw, 7)
        weather = {
            "county": county,
            "lat": coords["lat"],
            "lon": coords["lon"],
            **current,
            "ai_summary": weather_bundle.get("ai_summary", ""),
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
