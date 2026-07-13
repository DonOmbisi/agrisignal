"""
Pluggable price source interface for fetching commodity prices.

This module defines an abstract interface for price data sources, enabling
extension to multiple data providers (Kenyan sources, World Bank Pink Sheet, etc.)
without modifying core regression logic.

Extension point: Implement PriceSource for new data providers and register
in the PRICE_SOURCES registry below.
"""

from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta
from typing import Any
import httpx
import pandas as pd
import io

from services.supabase_client import get_supabase


class PriceSource(ABC):
    """Abstract interface for commodity price data sources."""
    
    @abstractmethod
    async def fetch_price(
        self,
        crop: str,
        region_id: str,
        date_range: tuple[date, date]
    ) -> list[dict[str, Any]]:
        """
        Fetch price data for a crop/region over a date range.
        
        Args:
            crop: Crop name (e.g., "Tea", "Coffee", "Maize")
            region_id: Region identifier (e.g., "KE_NAIROBI", "ET_ADDIS_ABABA")
            date_range: Tuple of (start_date, end_date)
        
        Returns:
            List of price records with keys: price_date, price_usd, source
        """
        pass
    
    @abstractmethod
    def get_commodity_mapping(self, crop: str) -> str:
        """
        Map crop name to commodity identifier for this data source.
        
        Args:
            crop: Internal crop name
        
        Returns:
            Commodity identifier used by this data source
        """
        pass


class KenyanPriceSource(PriceSource):
    """Kenyan-specific price source using existing Supabase commodity_prices table."""
    
    def __init__(self):
        self.commodity_map = {
            "Tea": "tea",
            "Coffee": "coffee",
            "Cut Flowers": "cut_flowers",
            "Avocado": "avocado",
            "French Beans": "vegetables",
            "Macadamia": "macadamia",
        }
    
    def get_commodity_mapping(self, crop: str) -> str:
        return self.commodity_map.get(crop, crop.lower())
    
    async def fetch_price(
        self,
        crop: str,
        region_id: str,
        date_range: tuple[date, date]
    ) -> list[dict[str, Any]]:
        client = get_supabase()
        if not client:
            return []
        
        commodity = self.get_commodity_mapping(crop)
        start_date, end_date = date_range
        
        result = (
            client.table("commodity_prices")
            .select("*")
            .eq("commodity", commodity)
            .gte("price_date", start_date.isoformat())
            .lte("price_date", end_date.isoformat())
            .order("price_date")
            .execute()
        )
        
        return [
            {
                "price_date": row["price_date"],
                "price_usd": row["price_usd"],
                "source": "kenyan_domestic",
            }
            for row in (result.data or [])
        ]


class WorldBankPinkSheetFileSource(PriceSource):
    """
    World Bank Pink Sheet commodity price adapter (Excel-based).
    
    Downloads and parses the World Bank Pink Sheet Excel file for historical
    commodity price data. The Pink Sheet is distributed as a monthly Excel file
    containing decades of price history for tracked commodities.
    
    Data source: https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/related/CMO-Historical-Data-Monthly.xlsx
    """
    
    # Direct download URL for the Pink Sheet Excel file
    PINK_SHEET_URL = "https://thedocs.worldbank.org/en/doc/18675f1d1639c7a34d463f59263ba0a2-0050012025/related/CMO-Historical-Data-Monthly.xlsx"
    
    def __init__(self):
        # Map crop names to Pink Sheet Excel column names
        # These are the actual column headers in the Pink Sheet Excel file
        self.commodity_map = {
            "Coffee": "Coffee, Arabica",  # Coffee, Arabica (ICO) - relevant to Kenyan exports
            "Tea": "Tea, Mombasa",  # Tea, Mombasa (Kenya's own tea auction - most relevant)
            "Maize": "Maize",  # Maize
            "Avocado": None,  # Not available in Pink Sheet
            "Cut Flowers": None,  # Not available in Pink Sheet
            "French Beans": None,  # Not available in Pink Sheet
            "Macadamia": None,  # Not available in Pink Sheet
        }
    
    def get_commodity_mapping(self, crop: str) -> str:
        column_name = self.commodity_map.get(crop)
        if column_name is None:
            raise ValueError(f"Crop {crop} not available in World Bank Pink Sheet")
        return column_name
    
    async def fetch_price(
        self,
        crop: str,
        region_id: str,
        date_range: tuple[date, date]
    ) -> list[dict[str, Any]]:
        column_name = self.get_commodity_mapping(crop)
        start_date, end_date = date_range
        
        print(f"Fetching Pink Sheet data for {crop} (column: {column_name})...")
        
        try:
            # Download the Excel file
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.get(self.PINK_SHEET_URL)
                resp.raise_for_status()
                excel_data = resp.content
            
            print(f"Downloaded Pink Sheet Excel file ({len(excel_data)} bytes)")
            
            # Parse Excel file with pandas using confirmed structure
            # Read without header first to find the correct row
            df_raw = pd.read_excel(io.BytesIO(excel_data), sheet_name="Monthly Prices", header=None)
            
            print(f"Raw sheet shape: {df_raw.shape}")
            print(f"First 5 rows of raw data:")
            print(df_raw.head(5).to_string())
            
            # The commodity names are in row index 4 (0-indexed)
            # Row 0-2: metadata
            # Row 3: "(monthly series are available only in nominal US dollars)"
            # Row 4: actual commodity names (Coffee, Arabica, Tea, avg 3 auctions, Maize, etc.)
            # Row 5: units (skip this)
            # Row 6+: data with YYYYMMM dates
            header_row = 4
            df = df_raw.iloc[header_row:].reset_index(drop=True)
            df.columns = df_raw.iloc[header_row].values
            
            print(f"\nUsing row {header_row} as header")
            print(f"Columns after setting header: {list(df.columns)[:10]}...")
            
            # Drop the units row (first row after setting header)
            df = df.iloc[1:].reset_index(drop=True)
            print(f"Dropped units row, new shape: {df.shape}")
            
            # Rename the first column (date column) to "date"
            df = df.rename(columns={df.columns[0]: "date"})
            print(f"Renamed first column to 'date'")
            print(f"Columns: {list(df.columns)[:10]}...")
            
            # For Tea, check coverage of Mombasa vs avg 3 auctions
            if crop == "Tea":
                tea_mombasa_col = "Tea, Mombasa"
                tea_avg_col = "Tea, avg 3 auctions"
                
                mombasa_coverage = df[tea_mombasa_col].notna().sum()
                avg_coverage = df[tea_avg_col].notna().sum()
                
                print(f"\nTea column coverage analysis:")
                print(f"  Tea, Mombasa: {mombasa_coverage} non-null values")
                print(f"  Tea, avg 3 auctions: {avg_coverage} non-null values")
                
                # Use Mombasa if it has better coverage
                if mombasa_coverage >= avg_coverage:
                    column_name = tea_mombasa_col
                    print(f"  Selected: Tea, Mombasa (Kenya's auction, better coverage)")
                else:
                    column_name = tea_avg_col
                    print(f"  Selected: Tea, avg 3 auctions (better coverage)")
            
            # Verify commodity column exists
            if column_name not in df.columns:
                print(f"ERROR: Column '{column_name}' not found in Pink Sheet")
                print(f"Available columns: {list(df.columns)}")
                return []
            
            # Parse YYYYMMM date format (e.g., "1960M01" → 1960-01-01)
            import re
            def parse_yyyymm_date(date_str):
                if pd.isna(date_str):
                    return None
                match = re.match(r"(\d{4})M(\d{2})", str(date_str))
                if match:
                    year, month = match.groups()
                    return pd.Timestamp(year=int(year), month=int(month), day=1)
                return None
            
            df["parsed_date"] = df["date"].apply(parse_yyyymm_date)
            df = df[df["parsed_date"].notna()]
            
            print(f"Parsed {len(df)} rows with valid dates")
            
            # Filter by date range
            df = df[(df["parsed_date"] >= pd.Timestamp(start_date)) & (df["parsed_date"] <= pd.Timestamp(end_date))]
            print(f"Filtered to {len(df)} rows within date range {start_date} to {end_date}")
            
            # Extract prices
            prices = []
            for _, row in df.iterrows():
                price_value = row.get(column_name)
                if pd.notna(price_value) and price_value > 0:
                    price_date = row["parsed_date"]
                    if pd.notna(price_date):
                        prices.append({
                            "price_date": price_date.strftime("%Y-%m-%d"),
                            "price_usd": float(price_value),
                            "source": "world_bank_pink_sheet",
                        })
            
            print(f"Parsed {len(prices)} price records for {crop}")
            
            # Print sample rows for verification
            if prices:
                print(f"\nSample parsed rows for {crop}:")
                for i, p in enumerate(prices[:10]):
                    print(f"  {i+1}. {p['price_date']}: ${p['price_usd']:.2f}")
                if len(prices) > 10:
                    print(f"  ... and {len(prices) - 10} more rows")
            
            return prices
            
        except Exception as e:
            print(f"ERROR: Pink Sheet fetch failed for {crop}: {e}")
            import traceback
            traceback.print_exc()
            return []


# Registry of available price sources
# Extension point: Add new sources here
PRICE_SOURCES: dict[str, PriceSource] = {
    "kenyan": KenyanPriceSource(),
    "world_bank": WorldBankPinkSheetFileSource(),
}


def get_price_source(source_name: str) -> PriceSource:
    """Get a price source by name."""
    if source_name not in PRICE_SOURCES:
        raise ValueError(f"Unknown price source: {source_name}")
    return PRICE_SOURCES[source_name]


def get_default_price_source(crop: str, region_id: str) -> PriceSource:
    """
    Determine the appropriate price source for a crop/region.
    
    Priority:
    1. Kenyan source for Kenyan regions (KE_*)
    2. World Bank Pink Sheet as global fallback
    
    Args:
        crop: Crop name
        region_id: Region identifier
    
    Returns:
        Appropriate PriceSource instance
    """
    # Kenyan regions use Kenyan price source
    if region_id.startswith("KE_"):
        return PRICE_SOURCES["kenyan"]
    
    # Non-Kenyan regions try World Bank first
    try:
        source = PRICE_SOURCES["world_bank"]
        # Check if crop is available in World Bank
        source.get_commodity_mapping(crop)
        return source
    except ValueError:
        # Fall back to Kenyan source if World Bank doesn't have the crop
        # (this allows using Kenyan prices as proxy for similar crops)
        return PRICE_SOURCES["kenyan"]
