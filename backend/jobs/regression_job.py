import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import statsmodels.api as sm

from config.crops import CROPS
from services.supabase_client import get_supabase
from services.validation import walk_forward_validate, pooled_walk_forward_validate

logger = logging.getLogger(__name__)


def run_regression_job() -> None:
    """Weekly job: fit OLS regression of lagged SRI vs 7-day-forward price change with walk-forward validation."""
    client = get_supabase()
    if not client:
        logger.warning("Supabase not configured - skipping regression job")
        return

    for crop in CROPS:
        commodity = CROPS[crop]["price_commodity"]
        try:
            # Fetch all risk scores for this crop across all counties
            risk_result = (
                client.table("risk_scores")
                .select("score_date, county, supply_risk")
                .eq("crop", crop)
                .order("score_date")
                .execute()
            )
            
            # Fetch price data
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
            risk_df = risk_df.sort_values("score_date").drop_duplicates(["score_date", "county"])

            price_df = pd.DataFrame(price_result.data)
            price_df["price_date"] = pd.to_datetime(price_df["price_date"])
            price_df = price_df.sort_values("price_date")
            price_df["delta_price_7d"] = price_df["price_usd"].pct_change(periods=7).shift(-7)

            # Merge risk and price data
            merged = risk_df.merge(
                price_df,
                left_on="score_date",
                right_on="price_date",
                how="inner",
            )
            
            if len(merged) < 10:
                logger.warning("Too few merged rows for %s (%d)", crop, len(merged))
                continue

            # Create lagged features
            merged["sri_lag1"] = merged["supply_risk"].shift(1)
            merged = merged.dropna(subset=["supply_risk", "sri_lag1", "delta_price_7d"])

            if len(merged) < 8:
                logger.warning("Insufficient data after lagging for %s (%d)", crop, len(merged))
                continue

            # Fit global model on all data for coefficient storage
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
                "Regression coefficients updated for %s: R2=%.3f", crop, row["r_squared"]
            )

            # Perform walk-forward validation per county-crop pair
            counties = merged["county"].unique()
            for county in counties:
                county_data = merged[merged["county"] == county].copy()
                
                # Try per-county validation first
                sri_series = county_data["supply_risk"].tolist()
                price_change_series = county_data["delta_price_7d"].tolist()
                
                per_county_validation = walk_forward_validate(sri_series, price_change_series)
                
                # If per-county validation is unreliable, try pooled
                if not per_county_validation["is_reliable"]:
                    logger.info(
                        "Insufficient data for %s/%s (%d folds), trying pooled model",
                        county, crop, per_county_validation["n_folds"]
                    )
                    pooled_validation = pooled_walk_forward_validate(
                        merged, county, crop
                    )
                    
                    # Compare and select better model
                    if pooled_validation["is_reliable"] and (
                        per_county_validation["directional_hit_rate"] is None or
                        pooled_validation["directional_hit_rate"] >= per_county_validation["directional_hit_rate"]
                    ):
                        validation_result = pooled_validation
                        logger.info(
                            "Using pooled model for %s/%s (hit rate: %.3f)",
                            county, crop, pooled_validation["directional_hit_rate"]
                        )
                    else:
                        validation_result = per_county_validation
                        validation_result["used_pooled_model"] = False
                else:
                    validation_result = per_county_validation
                    validation_result["used_pooled_model"] = False
                
                # Store validation metrics
                validation_row = {
                    "county": county,
                    "crop": crop,
                    "out_of_sample_r2": validation_result["out_of_sample_r2"],
                    "directional_hit_rate": validation_result["directional_hit_rate"],
                    "mae": validation_result["mae"],
                    "n_folds": validation_result["n_folds"],
                    "is_reliable": validation_result["is_reliable"],
                    "used_pooled_model": validation_result["used_pooled_model"],
                }
                client.table("regression_validation_metrics").insert(validation_row).execute()
                
                logger.info(
                    "Validation metrics for %s/%s: hit_rate=%.3f, n_folds=%d, reliable=%s",
                    county, crop,
                    validation_result["directional_hit_rate"],
                    validation_result["n_folds"],
                    validation_result["is_reliable"]
                )

        except Exception as e:
            logger.error("Regression failed for %s: %s", crop, e)
