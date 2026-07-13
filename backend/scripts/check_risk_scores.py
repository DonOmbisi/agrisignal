"""
Check if risk_scores data exists for regression analysis.
"""

import sys
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

from services.supabase_client import get_supabase

print("="*80)
print("RISK SCORES DATA CHECK")
print("="*80)

client = get_supabase()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

# Check risk_scores
result = client.table("risk_scores").select("*").execute()
print(f"\nTotal risk_scores records: {len(result.data)}")

if result.data:
    # Group by crop and county
    from collections import defaultdict
    crop_county_counts = defaultdict(lambda: defaultdict(int))
    
    for row in result.data:
        crop = row.get("crop", "unknown")
        county = row.get("county", "unknown")
        crop_county_counts[crop][county] += 1
    
    print("\nRisk scores by crop and county:")
    for crop in sorted(crop_county_counts.keys()):
        print(f"\n{crop}:")
        for county in sorted(crop_county_counts[crop].keys()):
            count = crop_county_counts[crop][county]
            print(f"  {county}: {count} records")
else:
    print("\nNo risk_scores data found.")
    print("Regression analysis requires risk_scores data to merge with price data.")
    print("Need to run daily_fetch_job.py to generate risk_scores first.")

print("\n" + "="*80)
