"""
Walk-forward validation for regression models.

This module implements expanding-window cross-validation to properly assess
the predictive skill of price signal models, replacing in-sample R² with
out-of-sample metrics.
"""

import logging
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm

logger = logging.getLogger(__name__)


def walk_forward_validate(
    sri_series: list[float],
    price_change_series: list[float],
    min_train_weeks: int = 8,
) -> dict[str, Any]:
    """
    Perform expanding-window walk-forward validation.
    
    Given chronologically ordered lagged SRI values and corresponding 7-day-forward
    price changes, fit on weeks 1..N (minimum min_train_weeks), predict week N+1,
    slide forward, repeat through all history.
    
    Args:
        sri_series: Chronological list of lagged Supply Risk Index values
        price_change_series: Corresponding 7-day-forward price changes
        min_train_weeks: Minimum weeks required for initial training window
    
    Returns:
        Dictionary with validation metrics:
        - out_of_sample_r2: R² on out-of-sample predictions
        - mae: Mean absolute error
        - directional_hit_rate: Fraction of correct sign predictions
        - n_folds: Number of valid walk-forward predictions
        - is_reliable: True if n_folds >= min_train_weeks
        - predictions: List of (actual, predicted) tuples for analysis
    """
    if len(sri_series) != len(price_change_series):
        raise ValueError("sri_series and price_change_series must have same length")
    
    if len(sri_series) < min_train_weeks + 1:
        logger.warning(
            "Insufficient data for walk-forward validation: %d observations "
            "(need at least %d)", len(sri_series), min_train_weeks + 1
        )
        return {
            "out_of_sample_r2": None,
            "mae": None,
            "directional_hit_rate": None,
            "n_folds": 0,
            "is_reliable": False,
            "predictions": [],
        }
    
    # Create lagged SRI feature (sri_lag1)
    sri_lag1 = np.array(sri_series[:-1])
    sri_current = np.array(sri_series[1:])
    price_changes = np.array(price_change_series[1:])
    
    predictions = []
    
    # Expanding window: start with min_train_weeks, expand by 1 each step
    for i in range(min_train_weeks, len(sri_current)):
        # Training data: weeks 0..i
        train_sri_lag1 = sri_lag1[:i]
        train_sri_current = sri_current[:i]
        train_price = price_changes[:i]
        
        # Test data: week i
        test_sri_lag1 = sri_lag1[i]
        test_sri_current = sri_current[i]
        test_price = price_changes[i]
        
        # Skip if training data has NaN
        if np.any(np.isnan(train_sri_lag1)) or np.any(np.isnan(train_sri_current)) or np.any(np.isnan(train_price)):
            logger.warning("Skipping fold %d due to NaN in training data", i)
            continue
        
        # Skip if test data has NaN
        if np.isnan(test_sri_lag1) or np.isnan(test_sri_current) or np.isnan(test_price):
            logger.warning("Skipping fold %d due to NaN in test data", i)
            continue
        
        try:
            # Fit OLS model on training window
            X_train = np.column_stack([train_sri_current, train_sri_lag1])
            X_train = sm.add_constant(X_train)
            y_train = train_price
            
            model = sm.OLS(y_train, X_train).fit()
            
            # Predict on test data
            X_test = np.array([[1, test_sri_current, test_sri_lag1]])
            predicted = model.predict(X_test)[0]
            
            predictions.append((test_price, predicted))
            
        except Exception as e:
            logger.warning("Walk-forward fold %d failed: %s", i, e)
            continue
    
    n_folds = len(predictions)
    
    if n_folds == 0:
        return {
            "out_of_sample_r2": None,
            "mae": None,
            "directional_hit_rate": None,
            "n_folds": 0,
            "is_reliable": False,
            "predictions": [],
        }
    
    # Compute metrics
    actuals = np.array([p[0] for p in predictions])
    predicted_vals = np.array([p[1] for p in predictions])
    
    # Mean Absolute Error
    mae = float(np.mean(np.abs(actuals - predicted_vals)))
    
    # Directional hit rate (sign agreement)
    actual_signs = np.sign(actuals)
    predicted_signs = np.sign(predicted_vals)
    # Handle zero as its own sign
    directional_hits = np.sum(actual_signs == predicted_signs)
    directional_hit_rate = float(directional_hits / n_folds)
    
    # Out-of-sample R²
    ss_res = np.sum((actuals - predicted_vals) ** 2)
    ss_tot = np.sum((actuals - np.mean(actuals)) ** 2)
    if ss_tot > 0:
        out_of_sample_r2 = float(1 - (ss_res / ss_tot))
    else:
        out_of_sample_r2 = 0.0
    
    is_reliable = n_folds >= min_train_weeks
    
    return {
        "out_of_sample_r2": out_of_sample_r2,
        "mae": mae,
        "directional_hit_rate": directional_hit_rate,
        "n_folds": n_folds,
        "is_reliable": is_reliable,
        "predictions": predictions,
    }


def pooled_walk_forward_validate(
    pooled_data: pd.DataFrame,
    target_county: str,
    target_crop: str,
    min_train_weeks: int = 8,
) -> dict[str, Any]:
    """
    Perform walk-forward validation on pooled data across multiple regions.
    
    When a single county-crop pair has insufficient observations, pool data
    across county-crop pairs sharing the same crop to improve validation.
    
    Args:
        pooled_data: DataFrame with columns (county, crop, score_date, supply_risk, delta_price_7d)
        target_county: The specific county we're validating for
        target_crop: The crop we're validating for
        min_train_weeks: Minimum weeks required for initial training window
    
    Returns:
        Same structure as walk_forward_validate, with additional metadata
    """
    # Filter to same crop across all counties
    crop_data = pooled_data[pooled_data["crop"] == target_crop].copy()
    
    if len(crop_data) < min_train_weeks + 1:
        logger.warning(
            "Insufficient pooled data for %s: %d observations",
            target_crop, len(crop_data)
        )
        return {
            "out_of_sample_r2": None,
            "mae": None,
            "directional_hit_rate": None,
            "n_folds": 0,
            "is_reliable": False,
            "predictions": [],
            "used_pooled_model": False,
        }
    
    # Sort chronologically
    crop_data = crop_data.sort_values("score_date")
    
    # Create lagged features
    crop_data["sri_lag1"] = crop_data["supply_risk"].shift(1)
    crop_data["delta_price_7d_lag1"] = crop_data.get("delta_price_7d", pd.Series([None] * len(crop_data))).shift(1)
    
    # Drop rows with NaN in lagged columns
    crop_data = crop_data.dropna(subset=["sri_lag1", "delta_price_7d_lag1"])
    
    if len(crop_data) < min_train_weeks + 1:
        return {
            "out_of_sample_r2": None,
            "mae": None,
            "directional_hit_rate": None,
            "n_folds": 0,
            "is_reliable": False,
            "predictions": [],
            "used_pooled_model": False,
        }
    
    # Extract series for validation
    sri_series = crop_data["supply_risk"].tolist()
    price_change_series = crop_data["delta_price_7d_lag1"].tolist()
    
    # Run walk-forward validation
    result = walk_forward_validate(sri_series, price_change_series, min_train_weeks)
    result["used_pooled_model"] = True
    
    return result
