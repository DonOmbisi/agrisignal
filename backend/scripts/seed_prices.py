"""
Seed commodity_prices with synthetic but realistic price series.

SYNTHETIC DATA - for development and regression model cold-start only.
Run: python -m scripts.seed_prices
"""

import os
import sys
from datetime import date, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv

load_dotenv()

from config.crops import CROPS
from services.supabase_client import get_supabase

# Base prices (USD/kg or index) and volatility per commodity
COMMODITY_BASE = {
    "tea": {"base": 2.85, "vol": 0.012, "trend": 0.0001},
    "coffee": {"base": 4.20, "vol": 0.018, "trend": -0.00005},
    "cut_flowers": {"base": 0.45, "vol": 0.025, "trend": 0.0002},
    "avocado": {"base": 3.10, "vol": 0.022, "trend": 0.00015},
    "vegetables": {"base": 1.20, "vol": 0.030, "trend": 0.0},
    "macadamia": {"base": 8.50, "vol": 0.015, "trend": 0.00008},
}


def generate_price_series(commodity: str, days: int = 365) -> list[dict]:
    cfg = COMMODITY_BASE[commodity]
    rng = np.random.default_rng(hash(commodity) % 2**31)
    prices = []
    price = cfg["base"]
    start = date.today() - timedelta(days=days)

    for i in range(days):
        seasonal = 0.05 * np.sin(2 * np.pi * i / 365)
        shock = rng.normal(0, cfg["vol"])
        price = max(0.1, price * (1 + cfg["trend"] + seasonal * 0.001 + shock))
        prices.append(
            {
                "price_date": (start + timedelta(days=i)).isoformat(),
                "commodity": commodity,
                "price_usd": round(float(price), 4),
                "source": "synthetic_seed",
            }
        )
    return prices


def seed_all(days: int = 365) -> None:
    client = get_supabase()
    if not client:
        print("ERROR: Configure SUPABASE_URL and SUPABASE_KEY in backend/.env")
        sys.exit(1)

    commodities = {CROPS[c]["price_commodity"] for c in CROPS}
    total = 0
    for commodity in commodities:
        rows = generate_price_series(commodity, days)
        for row in rows:
            client.table("commodity_prices").upsert(
                row, on_conflict="price_date,commodity"
            ).execute()
        total += len(rows)
        print(f"Seeded {len(rows)} rows for {commodity}")

    print(f"Done. Total rows upserted: {total}")


if __name__ == "__main__":
    seed_all()
