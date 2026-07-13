"""
Delete synthetic_demo rows for crops that now have real World Bank data.
"""

import sys
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

from services.supabase_client import get_supabase

print("="*80)
print("DELETING SYNTHETIC DEMO DATA FOR CROPS WITH REAL DATA")
print("="*80)

client = get_supabase()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

# Crops that now have real World Bank data
real_data_crops = ["coffee", "tea", "maize"]

for crop in real_data_crops:
    print(f"\nDeleting synthetic_demo rows for {crop}...")
    result = client.table("commodity_prices").delete().eq("commodity", crop).eq("source", "synthetic_demo").execute()
    print(f"  Deleted {len(result.data)} rows")

# Verify the cleanup
print("\n\nVerification - remaining records by commodity and source:")
from collections import defaultdict
commodity_source_counts = defaultdict(lambda: defaultdict(int))

result = client.table("commodity_prices").select("*").execute()
for row in result.data:
    commodity = row.get("commodity", "unknown")
    source = row.get("source", "unknown")
    commodity_source_counts[commodity][source] += 1

for commodity in sorted(commodity_source_counts.keys()):
    print(f"\n{commodity}:")
    for source in sorted(commodity_source_counts[commodity].keys()):
        count = commodity_source_counts[commodity][source]
        print(f"  {source}: {count} records")

print("\n" + "="*80)
print("CLEANUP COMPLETE")
print("="*80)
