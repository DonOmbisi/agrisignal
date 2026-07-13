"""
Add pilot regions and crops for Phase 2 proof-of-concept expansions.

This script adds:
1. Ethiopia coffee region (Sidama) - proves (crop, zone) re-keying works
2. Colombia coffee region (Antioquia) - alternative coffee region
3. Maize crop configuration - proves sector expansion path works
"""

import sys
import os

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Also add parent directory to ensure we can find modules
parent_dir = os.path.dirname(backend_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from services.supabase_client import get_supabase
except ImportError as e:
    print(f"Import error: {e}")
    print(f"Python path: {sys.path}")
    print(f"Backend dir: {backend_dir}")
    print(f"Parent dir: {parent_dir}")
    sys.exit(1)


def add_pilot_regions():
    """Add Ethiopia and Colombia coffee regions."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("Adding pilot coffee regions...")
    
    pilot_regions = [
        {
            "region_id": "ET_SIDAMA",
            "name": "Sidama",
            "country_code": "ET",
            "admin_level": "zone",
            "parent_region_id": None,
            "lat": 6.0,
            "lon": 38.5,
            "climate_zone": "Cfb",  # Highland climate (similar to Kenyan coffee zones)
        },
        {
            "region_id": "CO_ANTIOQUIA",
            "name": "Antioquia",
            "country_code": "CO",
            "admin_level": "department",
            "parent_region_id": None,
            "lat": 6.25,
            "lon": -75.5,
            "climate_zone": "Cfb",  # Andean highland climate
        },
    ]
    
    for region in pilot_regions:
        try:
            client.table("regions").upsert(region, on_conflict="region_id").execute()
            print(f"  Added region: {region['name']} ({region['region_id']})")
        except Exception as e:
            print(f"  Error adding {region['name']}: {e}")
    
    return True


def add_maize_crop_sensitivity():
    """Add maize crop climate sensitivity configurations."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("\nAdding maize crop sensitivity...")
    
    # Maize sensitivity weights (reasonable first-pass profile)
    # Maize is moderately drought-sensitive, temperature-sensitive
    maize_sensitivities = [
        {
            "crop": "Maize",
            "climate_zone": "Aw",  # Tropical savanna (Kenya)
            "drought_weight": 0.40,
            "temp_weight": 0.30,
            "wind_weight": 0.15,
            "flood_weight": 0.15,
        },
        {
            "crop": "Maize",
            "climate_zone": "Cfb",  # Highland (Ethiopia/Colombia)
            "drought_weight": 0.35,
            "temp_weight": 0.35,
            "wind_weight": 0.15,
            "flood_weight": 0.15,
        },
        {
            "crop": "Maize",
            "climate_zone": "Am",  # Tropical monsoon
            "drought_weight": 0.30,
            "temp_weight": 0.40,
            "wind_weight": 0.15,
            "flood_weight": 0.15,
        },
    ]
    
    for sensitivity in maize_sensitivities:
        try:
            client.table("crop_climate_sensitivity").upsert(
                sensitivity,
                on_conflict="crop,climate_zone"
            ).execute()
            print(f"  Added maize sensitivity for {sensitivity['climate_zone']}")
        except Exception as e:
            print(f"  Error adding maize sensitivity: {e}")
    
    return True


def add_coffee_climate_sensitivities():
    """Add coffee sensitivities for highland climate zones."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("\nAdding coffee sensitivities for pilot regions...")
    
    # Coffee in highland climates (Cfb) - similar to Kenyan highlands
    coffee_sensitivities = [
        {
            "crop": "Coffee",
            "climate_zone": "Cfb",
            "drought_weight": 0.30,
            "temp_weight": 0.40,
            "wind_weight": 0.15,
            "flood_weight": 0.15,
        },
    ]
    
    for sensitivity in coffee_sensitivities:
        try:
            client.table("crop_climate_sensitivity").upsert(
                sensitivity,
                on_conflict="crop,climate_zone"
            ).execute()
            print(f"  Added coffee sensitivity for {sensitivity['climate_zone']}")
        except Exception as e:
            print(f"  Error adding coffee sensitivity: {e}")
    
    return True


if __name__ == "__main__":
    print("Adding Phase 2 pilot regions and crops...")
    print("=" * 60)
    
    success = True
    success = add_pilot_regions() and success
    success = add_coffee_climate_sensitivities() and success
    success = add_maize_crop_sensitivity() and success
    
    print("=" * 60)
    if success:
        print("Pilot regions and crops added successfully!")
        print("\nNext steps:")
        print("1. Run migration script to backfill existing Kenyan data")
        print("2. Test /api/regions endpoint to see new regions")
        print("3. Test /api/risk with ET_SIDAMA/Coffee and CO_ANTIOQUIA/Coffee")
        print("4. Add maize to config/crops.py for full integration")
    else:
        print("Pilot setup completed with errors.")
        sys.exit(1)
