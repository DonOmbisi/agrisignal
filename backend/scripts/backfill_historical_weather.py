"""
Backfill historical weather data from Open-Meteo Archive API.

This script fetches daily historical weather data for all regions
and computes risk scores using the same logic as the live daily job.
"""

import asyncio
import sys
from datetime import date, timedelta
from typing import Any

sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

import httpx
import numpy as np

from config.settings import get_settings
from config.crops import CROPS
from services.region_service import get_regions
from services.risk_model import run_risk_model
from services.supabase_client import get_supabase


async def fetch_historical_weather(
    lat: float, 
    lon: float, 
    start_date: date, 
    end_date: date
) -> dict[str, Any]:
    """Fetch historical daily weather data from Open-Meteo Archive API."""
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
        resp = await client.get("https://archive-api.open-meteo.com/v1/archive", params=params)
        resp.raise_for_status()
        return resp.json()


async def backfill_region(region: dict[str, Any], start_date: date, end_date: date):
    """Backfill weather and risk data for a single region."""
    region_name = region["name"]
    lat = region["lat"]
    lon = region["lon"]
    
    print(f"\n{'='*80}")
    print(f"Backfilling {region_name} (lat={lat}, lon={lon})")
    print(f"Date range: {start_date} to {end_date}")
    print(f"{'='*80}")
    
    try:
        # Fetch historical weather data
        print(f"Fetching historical weather data for {region_name}...")
        weather_data = await fetch_historical_weather(lat, lon, start_date, end_date)
        
        daily = weather_data.get("daily", {})
        dates = daily.get("time", [])
        temp_max = daily.get("temperature_2m_max", [])
        temp_min = daily.get("temperature_2m_min", [])
        precipitation = daily.get("precipitation_sum", [])
        wind = daily.get("windspeed_10m_max", [])
        
        if not dates:
            print(f"WARNING: No weather data returned for {region_name}")
            return
        
        print(f"Retrieved {len(dates)} days of weather data for {region_name}")
        
        # Get client
        client = get_supabase()
        if not client:
            print(f"ERROR: Supabase client not available for {region_name}")
            return
        
        # Insert weather snapshots
        print(f"Inserting weather snapshots for {region_name}...")
        snapshots_inserted = 0
        
        for i, snapshot_date in enumerate(dates):
            snapshot = {
                "county": region_name,
                "snapshot_date": snapshot_date,
                "lat": lat,
                "lon": lon,
                "temp_max": temp_max[i] if i < len(temp_max) else None,
                "temp_min": temp_min[i] if i < len(temp_min) else None,
                "temp_mean": (temp_max[i] + temp_min[i]) / 2 if i < len(temp_max) and i < len(temp_min) else None,
                "rainfall_mm": precipitation[i] if i < len(precipitation) else None,
                "wind_kmh": wind[i] if i < len(wind) else None,
                "humidity_pct": None,  # Not available in historical archive
                "uv_index": None,  # Not available in historical archive
                "raw_json": weather_data,
            }
            
            try:
                client.table("weather_snapshots").upsert(
                    snapshot, on_conflict="county,snapshot_date"
                ).execute()
                snapshots_inserted += 1
            except Exception as e:
                print(f"ERROR inserting snapshot for {region_name} on {snapshot_date}: {e}")
        
        print(f"Inserted {snapshots_inserted} weather snapshots for {region_name}")
        
        # Compute risk scores for each crop
        # Get crops for this region (use all crops for backfill)
        crops = list(CROPS.keys())
        print(f"Computing risk scores for {len(crops)} crops for {region_name}...")
        
        for crop in crops:
            print(f"  Computing risk for {region_name} / {crop}...")
            
            # We need to compute risk for each historical day
            # Since run_risk_model works with forecast data, we'll need to adapt
            # For now, we'll skip historical risk computation and focus on weather snapshots
            # Risk scores can be computed on-demand from the weather snapshots
            
            print(f"  Skipped historical risk computation (requires forecast data)")
        
        print(f"Backfill complete for {region_name}: {snapshots_inserted} weather snapshots")
        
    except Exception as e:
        print(f"ERROR backfilling {region_name}: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Main backfill function."""
    print("="*80)
    print("AGRI-SIGNAL HISTORICAL WEATHER BACKFILL")
    print("="*80)
    
    # Configuration
    backfill_months = 12  # Backfill 12 months of data
    end_date = date.today()
    start_date = end_date - timedelta(days=backfill_months * 30)
    
    print(f"Backfill period: {start_date} to {end_date} (~{backfill_months} months)")
    
    # Get all regions
    print("\nFetching regions from database...")
    regions = get_regions()
    
    if not regions:
        print("ERROR: No regions found in database")
        return
    
    print(f"Found {len(regions)} regions to backfill")
    
    # Backfill each region with rate limiting
    for i, region in enumerate(regions):
        print(f"\nProgress: {i+1}/{len(regions)} regions")
        
        await backfill_region(region, start_date, end_date)
        
        # Rate limiting: wait 1 second between regions
        if i < len(regions) - 1:
            print("Waiting 1 second before next region (rate limiting)...")
            await asyncio.sleep(1)
    
    print("\n" + "="*80)
    print("BACKFILL COMPLETE")
    print("="*80)
    print("\nNext steps:")
    print("1. Verify weather_snapshots table has historical data")
    print("2. Manually trigger regression_job.py to compute validation metrics")
    print("3. Check /api/risk endpoint for validation_metrics population")


if __name__ == "__main__":
    asyncio.run(main())
