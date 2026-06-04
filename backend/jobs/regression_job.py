import logging

import numpy as np
import pandas as pd
import statsmodels.api as sm

from config.crops import CROPS
from services.supabase_client import get_supabase

logger = logging.getLogger(__name__)


def run_regression_job() -> None:
    """Weekly job: fit OLS regression of lagged SRI vs 7-day-forward price change."""
    client = get_supabase()
    if not client:
        logger.warning("Supabase not configured - skipping regression job")
        return

    for crop in CROPS:
        commodity = CROPS[crop]["price_commodity"]
        try:
            risk_result = (
                client.table("risk_scores")
                .select("score_date, supply_risk")
                .eq("crop", crop)
                .order("score_date", desc=True)
                .limit(90)
                .execute()
            )
            price_result = (
                client.table("commodity_prices")
                .select("price_date, price_usd")
                .eq("commodity", commodity)
                .order("price_date")
                .execute()
            )

            if not risk_result.data or not price_result.data:
                logger.warning("Insufficient data for %s regression", crop)
                continue

            risk_df = pd.DataFrame(risk_result.data)
            risk_df["score_date"] = pd.to_datetime(risk_df["score_date"])
            risk_df = risk_df.sort_values("score_date").drop_duplicates("score_date")

            price_df = pd.DataFrame(price_result.data)
            price_df["price_date"] = pd.to_datetime(price_df["price_date"])
            price_df = price_df.sort_values("price_date")
            price_df["delta_price_7d"] = price_df["price_usd"].pct_change(periods=7).shift(-7)

            merged = risk_df.merge(
                price_df,
                left_on="score_date",
                right_on="price_date",
                how="inner",
            )
            if len(merged) < 10:
                logger.warning("Too few merged rows for %s (%d)", crop, len(merged))
                continue

            merged["sri_lag1"] = merged["supply_risk"].shift(1)
            merged = merged.dropna(subset=["supply_risk", "sri_lag1", "delta_price_7d"])

            if len(merged) < 8:
                continue

            X = merged[["supply_risk", "sri_lag1"]]
            X = sm.add_constant(X)
            y = merged["delta_price_7d"]

            model = sm.OLS(y, X).fit()
            params = model.params

            row = {
                "crop": crop,
                "beta_0": float(params.get("const", 0)),
                "beta_sri": float(params.get("supply_risk", 0)),
                "beta_sri_lag1": float(params.get("sri_lag1", 0)),
                "r_squared": float(model.rsquared),
            }
            client.table("regression_coefficients").upsert(row, on_conflict="crop").execute()
            logger.info(
                "Regression updated for %s: R2=%.3f", crop, row["r_squared"]
            )

        except Exception as e:
            logger.error("Regression failed for %s: %s", crop, e)
