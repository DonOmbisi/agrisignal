"""
Inspect World Bank Pink Sheet Excel file structure.
This script downloads and examines the Excel file to understand its structure.
"""

import sys
import pandas as pd
import httpx
import io

sys.path.insert(0, 'c:\\Users\\donmi\\Music\\agrisignal\\backend')

PINK_SHEET_URL = "https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/related/CMO-Historical-Data-Monthly.xlsx"

print("="*80)
print("INSPECTING WORLD BANK PINK SHEET EXCEL STRUCTURE")
print("="*80)

# Download the Excel file
print(f"\nDownloading from: {PINK_SHEET_URL}")
resp = httpx.get(PINK_SHEET_URL, timeout=60.0)
resp.raise_for_status()
print(f"Downloaded {len(resp.content)} bytes")

# Parse Excel file
df_dict = pd.read_excel(io.BytesIO(resp.content), sheet_name=None)

print(f"\nFound {len(df_dict)} sheets:")
for sheet_name in df_dict.keys():
    print(f"  - {sheet_name}")

# Inspect each sheet
for sheet_name, df in df_dict.items():
    print(f"\n{'='*80}")
    print(f"SHEET: {sheet_name}")
    print(f"{'='*80}")
    print(f"Shape: {df.shape}")
    print(f"\nFirst 10 rows (raw):")
    print(df.head(10).to_string())
    
    print(f"\nColumn names:")
    print(list(df.columns))
    
    # Look for rows that might contain actual headers
    print(f"\nSearching for potential header rows...")
    for i in range(min(20, len(df))):
        row_values = df.iloc[i].dropna().tolist()
        if row_values:
            print(f"Row {i}: {row_values[:5]}...")  # Show first 5 non-null values

print("\n" + "="*80)
print("INSPECTION COMPLETE")
print("="*80)
