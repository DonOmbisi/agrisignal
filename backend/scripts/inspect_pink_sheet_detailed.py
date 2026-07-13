"""
Detailed inspection of Pink Sheet Excel structure to find exact header row.
"""

import sys
import pandas as pd
import httpx
import io

sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

PINK_SHEET_URL = "https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/related/CMO-Historical-Data-Monthly.xlsx"

print("="*80)
print("DETAILED PINK SHEET STRUCTURE INSPECTION")
print("="*80)

resp = httpx.get(PINK_SHEET_URL, timeout=60.0)
resp.raise_for_status()

# Try different header rows to find the right one
for header_row in range(10):
    print(f"\n{'='*80}")
    print(f"Trying header={header_row}")
    print(f"{'='*80}")
    
    try:
        df = pd.read_excel(io.BytesIO(resp.content), sheet_name="Monthly Prices", header=header_row)
        print(f"Shape: {df.shape}")
        print(f"First row (index 0):")
        print(df.iloc[0].to_string())
        
        # Check if we have meaningful column names
        meaningful_cols = [col for col in df.columns if "Unnamed" not in str(col)]
        print(f"\nMeaningful column names: {meaningful_cols[:10]}")
        
        # Check if key commodities are in columns
        key_commodities = ["Coffee", "Tea", "Maize"]
        found_commodities = [commodity for commodity in key_commodities 
                            if any(commodity in str(col) for col in df.columns)]
        print(f"Found commodities in columns: {found_commodities}")
        
        if found_commodities:
            print(f"\n*** HEADER ROW {header_row} LOOKS PROMISING ***")
            print(f"First 5 rows:")
            print(df.head(5).to_string())
            break
            
    except Exception as e:
        print(f"Error with header={header_row}: {e}")

print("\n" + "="*80)
print("INSPECTION COMPLETE")
print("="*80)
