"""
Region service for managing geographic regions.

This service replaces the hardcoded config/counties.py with a database-backed
regions table, enabling multi-country support while maintaining backward
compatibility with existing Kenyan county endpoints.
"""

from typing import Any
from services.supabase_client import get_supabase
from services.cache import get_cache, set_cache


def get_regions(country_code: str | None = None) -> list[dict[str, Any]]:
    """
    Fetch all regions, optionally filtered by country code.
    
    Args:
        country_code: Optional ISO country code filter (e.g., "KE", "ET")
    
    Returns:
        List of region dictionaries with id, region_id, name, lat, lon, climate_zone
    """
    cache_key = ("regions", country_code or "all")
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    
    client = get_supabase()
    if not client:
        return []
    
    query = client.table("regions").select("*")
    if country_code:
        query = query.eq("country_code", country_code)
    
    result = query.execute()
    
    regions = [
        {
            "id": r["id"],
            "region_id": r["region_id"],
            "name": r["name"],
            "country_code": r["country_code"],
            "admin_level": r["admin_level"],
            "lat": r["lat"],
            "lon": r["lon"],
            "climate_zone": r.get("climate_zone"),
        }
        for r in (result.data or [])
    ]
    
    return set_cache(cache_key, regions, ttl_seconds=3600)


def get_region_by_id(region_id: str) -> dict[str, Any] | None:
    """Fetch a single region by its region_id."""
    cache_key = ("region", region_id)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    
    client = get_supabase()
    if not client:
        return None
    
    result = client.table("regions").select("*").eq("region_id", region_id).limit(1).execute()
    
    if result.data:
        r = result.data[0]
        region = {
            "id": r["id"],
            "region_id": r["region_id"],
            "name": r["name"],
            "country_code": r["country_code"],
            "admin_level": r["admin_level"],
            "lat": r["lat"],
            "lon": r["lon"],
            "climate_zone": r.get("climate_zone"),
        }
        return set_cache(cache_key, region, ttl_seconds=3600)
    
    return None


def get_region_by_name(name: str, country_code: str | None = None) -> dict[str, Any] | None:
    """
    Fetch a region by name, optionally filtered by country.
    
    This provides backward compatibility for existing county-based endpoints.
    If country_code is provided, it's used as a hint but not required.
    """
    cache_key = ("region_by_name", name, country_code or "all")
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    
    client = get_supabase()
    if not client:
        return None
    
    # First try with country filter if provided
    query = client.table("regions").select("*").eq("name", name)
    if country_code:
        query = query.eq("country_code", country_code)
    
    result = query.limit(1).execute()
    
    # If no result with country filter, try without it
    if not result.data and country_code:
        result = (
            client.table("regions")
            .select("*")
            .eq("name", name)
            .limit(1)
            .execute()
        )
    
    if result.data:
        r = result.data[0]
        region = {
            "id": r["id"],
            "region_id": r["region_id"],
            "name": r["name"],
            "country_code": r["country_code"],
            "admin_level": r["admin_level"],
            "lat": r["lat"],
            "lon": r["lon"],
            "climate_zone": r.get("climate_zone"),
        }
        return set_cache(cache_key, region, ttl_seconds=3600)
    
    return None


def get_crop_sensitivity(crop: str, climate_zone: str) -> dict[str, float] | None:
    """
    Fetch crop sensitivity weights for a specific climate zone.
    
    Args:
        crop: Crop name (e.g., "Tea", "Coffee")
        climate_zone: Köppen climate zone code (e.g., "Aw", "Cfb")
    
    Returns:
        Dictionary with drought_weight, temp_weight, wind_weight, flood_weight
    """
    cache_key = ("crop_sensitivity", crop, climate_zone)
    cached = get_cache(cache_key)
    if cached is not None:
        return cached
    
    client = get_supabase()
    if not client:
        return None
    
    result = (
        client.table("crop_climate_sensitivity")
        .select("*")
        .eq("crop", crop)
        .eq("climate_zone", climate_zone)
        .limit(1)
        .execute()
    )
    
    if result.data:
        r = result.data[0]
        weights = {
            "drought": r["drought_weight"],
            "temp": r["temp_weight"],
            "wind": r["wind_weight"],
            "flood": r["flood_weight"],
        }
        return set_cache(cache_key, weights, ttl_seconds=3600)
    
    return None


def get_region_crops(region_id: str) -> list[str]:
    """
    Get list of crops configured for a region.
    
    For now, this returns all crops. In the future, this could be
    region-specific based on agricultural suitability.
    """
    # For backward compatibility, return all crops
    # This can be enhanced with a region_crops mapping table later
    from config.crops import CROPS
    return list(CROPS.keys())
