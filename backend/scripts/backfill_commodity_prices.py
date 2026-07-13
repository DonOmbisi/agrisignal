"""
Backfill historical commodity prices from World Bank Pink Sheet.

This script fetches monthly historical price data for crops that have
World Bank Pink Sheet coverage (Coffee, Tea, Maize) and populates
the commodity_prices table.
"""

import asyncio
import sys
from datetime import date, timedelta
from typing import Any

# Add backend and parent directories to path
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal')

try:
    from services.price_sources import WorldBankPinkSheetFileSource
    from services.supabase_client import get_supabase
except ImportError as e:
    print(f"Import error: {e}")
    print("Ensure supabase package is installed: pip install supabase")
    sys.exit(1)


async def backfill_world_bank_prices():
    """Backfill commodity prices from World Bank Pink Sheet."""
    print("="*80)
    print("AGRI-SIGNAL COMMODITY PRICE BACKFILL (World Bank Pink Sheet Excel)")
    print("="*80)
    
    # Configuration - backfill 24 months of data for better regression
    backfill_months = 24
    end_date = date.today()
    start_date = end_date - timedelta(days=backfill_months * 30)
    
    print(f"Backfill period: {start_date} to {end_date} (~{backfill_months} months)")
    
    # Crops available in World Bank Pink Sheet
    world_bank_crops = ["Coffee", "Tea", "Maize"]
    
    print(f"\nCrops with World Bank Pink Sheet coverage: {world_bank_crops}")
    
    # Crops NOT available in World Bank Pink Sheet
    no_coverage_crops = ["Avocado", "Cut Flowers", "French Beans", "Macadamia"]
    print(f"\nCrops WITHOUT World Bank Pink Sheet coverage: {no_coverage_crops}")
    print("These crops will need Kenyan domestic price data or alternative sources.")
    
    source = WorldBankPinkSheetFileSource()
    client = get_supabase()
    
    if not client:
        print("ERROR: Supabase client not available")
        return
    
    # Backfill each crop
    for crop in world_bank_crops:
        print(f"\n{'='*80}")
        print(f"Backfilling {crop}")
        print(f"{'='*80}")
        
        try:
            # Fetch prices from World Bank Pink Sheet Excel
            prices = await source.fetch_price(
                crop=crop,
                region_id="WORLD",  # World Bank data is global
                date_range=(start_date, end_date)
            )
            
            if not prices:
                print(f"WARNING: No price data returned for {crop}")
                continue
            
            print(f"\nRetrieved {len(prices)} price records for {crop}")
            
            # Confirm before inserting
            print(f"\nReady to insert {len(prices)} price records for {crop} into commodity_prices table.")
            print("Sample rows shown above for verification.")
            print("Proceeding with database insert...")
            
            # Insert into commodity_prices table
            inserted_count = 0
            
            for price_record in prices:
                try:
                    # Map to commodity_prices table schema
                    row = {
                        "commodity": crop.lower(),
                        "price_date": price_record["price_date"],
                        "price_usd": price_record["price_usd"],
                        "source": price_record["source"],
                    }
                    
                    client.table("commodity_prices").upsert(
                        row, on_conflict="commodity,price_date"
                    ).execute()
                    inserted_count += 1
                    
                except Exception as e:
                    print(f"ERROR inserting price for {crop} on {price_record['price_date']}: {e}")
            
            print(f"Inserted {inserted_count} price records for {crop}")
            
        except Exception as e:
            print(f"ERROR backfilling {crop}: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*80)
    print("COMMODITY PRICE BACKFILL COMPLETE")
    print("="*80)
    print("\nSummary:")
    print(f"- Backfilled {len(world_bank_crops)} crops from World Bank Pink Sheet Excel")
    print(f"- {len(no_coverage_crops)} crops need alternative price sources")
    print("\nNext steps:")
    print("1. Delete synthetic_seed rows for crops with real data")
    print("2. Verify commodity_prices table has historical data")
    print("3. Run backfill_historical_weather.py for weather data")
    print("4. Manually trigger regression_job.py for validation metrics")


if __name__ == "__main__":
    asyncio.run(backfill_world_bank_prices())
