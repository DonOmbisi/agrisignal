"""
Check regression validation metrics after running regression job with real data.
"""

import sys
sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

from services.supabase_client import get_supabase

print("="*80)
print("REGRESSION VALIDATION METRICS CHECK")
print("="*80)

client = get_supabase()
if not client:
    print("ERROR: Supabase client not available")
    sys.exit(1)

# Get validation metrics
result = client.table("regression_validation_metrics").select("*").order("fitted_at", desc=True).execute()

print(f"\nTotal validation records: {len(result.data)}")

# Group by crop
from collections import defaultdict
crop_metrics = defaultdict(list)

for row in result.data:
    crop = row.get("crop", "unknown")
    crop_metrics[crop].append(row)

print("\nValidation metrics by crop:")
for crop in sorted(crop_metrics.keys()):
    print(f"\n{crop}:")
    for metric in crop_metrics[crop][:3]:  # Show most recent 3
        county = metric.get("county", "unknown")
        hit_rate = metric.get("directional_hit_rate")
        n_folds = metric.get("n_folds")
        is_reliable = metric.get("is_reliable")
        used_pooled = metric.get("used_pooled_model")
        print(f"  {county}: hit_rate={hit_rate:.3f}, n_folds={n_folds}, reliable={is_reliable}, pooled={used_pooled}")

# Get regression coefficients
print("\n\nRegression coefficients:")
result = client.table("regression_coefficients").select("*").execute()
for row in result.data:
    crop = row.get("crop")
    r_squared = row.get("r_squared")
    beta_sri = row.get("beta_sri")
    print(f"  {crop}: R2={r_squared:.3f}, beta_sri={beta_sri:.3f}")

print("\n" + "="*80)
