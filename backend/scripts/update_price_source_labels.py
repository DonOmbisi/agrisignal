"""
Update commodity_prices table to rename synthetic_seed to synthetic_demo.
This makes the data provenance clear in the database.
"""

import sys
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

from services.supabase_client import get_supabase

print("="*80)
print("UPDATING PRICE SOURCE LABELS")
print("="*80)

client = get_supabase()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

# Update all synthetic_seed rows to synthetic_demo
print("\nUpdating synthetic_seed -> synthetic_demo...")
result = client.table("commodity_prices").update({"source": "synthetic_demo"}).eq("source", "synthetic_seed").execute()

print(f"Updated {len(result.data)} rows")

# Verify the update
print("\nVerifying source labels...")
result = client.table("commodity_prices").select("source").execute()
source_counts = {}
for row in result.data:
    source = row.get("source")
    source_counts[source] = source_counts.get(source, 0) + 1

print("\nSource distribution:")
for source, count in source_counts.items():
    print(f"  {source}: {count} rows")

print("\n" + "="*80)
print("UPDATE COMPLETE")
print("="*80)
