import logging
from datetime import date

from config.counties import COUNTIES, COUNTY_CROPS
from services.risk_model import run_risk_model
from services.supabase_client import get_supabase
from services.weather_service import fetch_weather, get_current_weather

logger = logging.getLogger(__name__)


async def run_daily_fetch() -> None:
    """Daily job: fetch weather snapshots and compute risk scores."""
    logger.info("Starting daily weather fetch job")
    client = get_supabase()

    for county, coords in COUNTIES.items():
        lat, lon = coords["lat"], coords["lon"]
        try:
            logger.info("Fetching weather for %s (lat=%s, lon=%s)", county, lat, lon)
            current = await get_current_weather(lat, lon)
            weather_raw = await fetch_weather(lat, lon, days=1, ai=False)

            if client:
                snapshot = {
                    "county": county,
                    "snapshot_date": date.today().isoformat(),
                    "lat": lat,
                    "lon": lon,
                    "temp_max": current.get("temp"),
                    "temp_min": current.get("temp"),
                    "temp_mean": current.get("temp"),
                    "rainfall_mm": current.get("rainfall_today"),
                    "wind_kmh": current.get("wind"),
                    "humidity_pct": current.get("humidity"),
                    "uv_index": current.get("uv_index"),
                    "raw_json": weather_raw,
                }
                client.table("weather_snapshots").upsert(
                    snapshot, on_conflict="county,snapshot_date"
                ).execute()
                logger.info("Stored weather snapshot for %s on %s", county, date.today().isoformat())
            else:
                logger.error("Supabase client not available - cannot store weather snapshot for %s", county)

            crops = COUNTY_CROPS.get(county, [])
            if not crops:
                logger.info("No configured export crops for %s; skipping risk scores", county)
                continue

            for crop in crops:
                try:
                    logger.info("Computing risk model for %s / %s", county, crop)
                    await run_risk_model(county, crop, lat, lon, store=True)
                    logger.info("Successfully computed risk for %s / %s", county, crop)
                except Exception as e:
                    logger.error("ERROR: Risk model failed for %s / %s: %s", county, crop, e, exc_info=True)

        except Exception as e:
            logger.error("ERROR: Daily fetch failed for %s (lat=%s, lon=%s): %s", county, lat, lon, e, exc_info=True)
            # Continue to next county instead of stopping the entire job

    logger.info("Daily weather fetch job complete")
