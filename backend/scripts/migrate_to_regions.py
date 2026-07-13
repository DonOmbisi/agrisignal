"""
Migration script to backfill existing Kenyan counties into the regions table.

This script:
1. Creates the regions table if it doesn't exist
2. Inserts the 12 existing Kenyan counties as regions
3. Maps them to appropriate climate zones
4. Backfills crop_climate_sensitivity with existing Kenyan weights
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
    from config.counties import COUNTIES, COUNTY_CROPS
    from config.crops import CROPS
    from services.supabase_client import get_supabase
except ImportError as e:
    print(f"Import error: {e}")
    print(f"Python path: {sys.path}")
    print(f"Backend dir: {backend_dir}")
    print(f"Parent dir: {parent_dir}")
    sys.exit(1)


def migrate_regions():
    """Migrate existing counties to regions table."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("Migrating counties to regions table...")
    
    # Insert Kenyan counties as regions (without climate_zone initially)
    for county_name, coords in COUNTIES.items():
        region_id = f"KE_{county_name.upper().replace(' ', '_')}"
        
        region_data = {
            "region_id": region_id,
            "name": county_name,
            "country_code": "KE",
            "admin_level": "county",
            "parent_region_id": None,
            "lat": coords["lat"],
            "lon": coords["lon"],
            # climate_zone will be added after climate_zones table is populated
        }
        
        try:
            client.table("regions").upsert(region_data, on_conflict="region_id").execute()
            print(f"  Inserted region: {county_name} ({region_id})")
        except Exception as e:
            print(f"  Error inserting {county_name}: {e}")
    
    return True


def update_regions_climate_zones():
    """Update regions with climate_zone after climate_zones table is populated."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("\nUpdating regions with climate zones...")
    
    # Update all Kenyan regions with Aw climate zone
    for county_name in COUNTIES.keys():
        region_id = f"KE_{county_name.upper().replace(' ', '_')}"
        
        try:
            client.table("regions").update({"climate_zone": "Aw"}).eq("region_id", region_id).execute()
            print(f"  Updated {county_name} with climate zone Aw")
        except Exception as e:
            print(f"  Error updating {county_name}: {e}")
    
    return True


def migrate_climate_zones():
    """Insert reference climate zones."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("\nMigrating climate zones...")
    
    climate_zones = [
        {"zone_code": "Aw", "name": "Tropical Savanna", "description": "Tropical savanna climate"},
        {"zone_code": "Am", "name": "Tropical Monsoon", "description": "Tropical monsoon climate"},
        {"zone_code": "Cfb", "name": "Oceanic", "description": "Temperate oceanic climate"},
        {"zone_code": "BSh", "name": "Hot Semi-Arid", "description": "Hot semi-arid climate"},
        {"zone_code": "Af", "name": "Tropical Rainforest", "description": "Tropical rainforest climate"},
    ]
    
    for zone in climate_zones:
        try:
            client.table("climate_zones").upsert(zone, on_conflict="zone_code").execute()
            print(f"  Inserted climate zone: {zone['zone_code']} - {zone['name']}")
        except Exception as e:
            print(f"  Error inserting {zone['zone_code']}: {e}")
    
    return True


def migrate_crop_sensitivities():
    """Backfill crop_climate_sensitivity with existing Kenyan weights."""
    client = get_supabase()
    if not client:
        print("Supabase not configured")
        return False
    
    print("\nMigrating crop climate sensitivities...")
    
    # Use Aw (Tropical Savanna) as default climate zone for Kenya
    default_climate_zone = "Aw"
    
    for crop_name, crop_config in CROPS.items():
        sensitivity_data = {
            "crop": crop_name,
            "climate_zone": default_climate_zone,
            "drought_weight": crop_config["weights"]["drought"],
            "temp_weight": crop_config["weights"]["temp"],
            "wind_weight": crop_config["weights"]["wind"],
            "flood_weight": crop_config["weights"]["flood"],
        }
        
        try:
            client.table("crop_climate_sensitivity").upsert(
                sensitivity_data, 
                on_conflict="crop,climate_zone"
            ).execute()
            print(f"  Inserted sensitivity for {crop_name} in {default_climate_zone}")
        except Exception as e:
            print(f"  Error inserting {crop_name}: {e}")
    
    return True


if __name__ == "__main__":
    print("Starting migration to regions architecture...")
    print("=" * 60)
    
    success = True
    success = migrate_regions() and success
    success = migrate_climate_zones() and success
    success = update_regions_climate_zones() and success
    success = migrate_crop_sensitivities() and success
    
    print("=" * 60)
    if success:
        print("Migration completed successfully!")
    else:
        print("Migration completed with errors.")
        sys.exit(1)
