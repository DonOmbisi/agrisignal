"""
Check what commodity price data is currently in the database.
"""

import sys
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

from services.supabase_client import get_supabase

print("="*80)
print("COMMODITY PRICES DATABASE CHECK")
print("="*80)

client = get_supabase()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

# Check all data
result = client.table("commodity_prices").select("*").execute()
print(f"\nTotal records: {len(result.data)}")

# Group by commodity and source
from collections import defaultdict
commodity_source_counts = defaultdict(lambda: defaultdict(int))

for row in result.data:
    commodity = row.get("commodity", "unknown")
    source = row.get("source", "unknown")
    commodity_source_counts[commodity][source] += 1

print("\nRecords by commodity and source:")
for commodity in sorted(commodity_source_counts.keys()):
    print(f"\n{commodity}:")
    for source in sorted(commodity_source_counts[commodity].keys()):
        count = commodity_source_counts[commodity][source]
        print(f"  {source}: {count} records")

# Show sample of recent world_bank_pink_sheet data
print("\n\nRecent world_bank_pink_sheet records:")
result = client.table("commodity_prices").select("*").eq("source", "world_bank_pink_sheet").order("price_date", desc=True).limit(10).execute()
for row in result.data:
    print(f"  {row['commodity']}: {row['price_date']} - ${row['price_usd']:.2f}")

print("\n" + "="*80)
