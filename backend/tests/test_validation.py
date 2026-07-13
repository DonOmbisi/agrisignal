"""
Tests for walk-forward validation functions.

This module tests the validation logic with synthetic data to ensure:
1. Clean linear relationships produce high directional hit rates
2. Noisy relationships produce lower hit rates
3. Insufficient data is correctly flagged as unreliable
"""

import pytest
import numpy as np
from services.validation import walk_forward_validate


def test_walk_forward_clean_linear_relationship():
    """Test that a clean linear relationship produces high directional accuracy."""
    # Create synthetic data with clear linear relationship
    # Higher SRI -> Higher price changes
    np.random.seed(42)
    n_points = 20
    
    sri_values = np.linspace(30, 70, n_points)
    # Price changes increase with SRI (linear relationship + small noise)
    price_changes = 0.01 * (sri_values - 50) + np.random.normal(0, 0.002, n_points)
    
    result = walk_forward_validate(
        sri_values.tolist(),
        price_changes.tolist(),
        min_train_weeks=8
    )
    
    # Should have enough folds
    assert result["n_folds"] >= 8
    assert result["is_reliable"] == True
    
    # Directional hit rate should be high (> 70% for clean relationship)
    assert result["directional_hit_rate"] > 0.7
    
    # Out-of-sample R² should be positive
    assert result["out_of_sample_r2"] is not None
    assert result["out_of_sample_r2"] > 0
    
    # MAE should be reasonable
    assert result["mae"] is not None
    assert result["mae"] > 0


def test_walk_forward_noisy_relationship():
    """Test that noisy relationships produce lower directional accuracy."""
    np.random.seed(123)
    n_points = 20
    
    sri_values = np.linspace(30, 70, n_points)
    # Price changes with high noise (weak relationship)
    price_changes = 0.005 * (sri_values - 50) + np.random.normal(0, 0.02, n_points)
    
    result = walk_forward_validate(
        sri_values.tolist(),
        price_changes.tolist(),
        min_train_weeks=8
    )
    
    # Should have enough folds
    assert result["n_folds"] >= 8
    assert result["is_reliable"] == True
    
    # Directional hit rate should be lower than clean case
    # (around 50% for random noise)
    assert result["directional_hit_rate"] < 0.8
    
    # Out-of-sample R² may be negative for poor model
    assert result["out_of_sample_r2"] is not None


def test_walk_forward_insufficient_data():
    """Test that insufficient data is correctly flagged as unreliable."""
    # Only 10 data points (less than min_train_weeks + 1)
    sri_values = [40, 45, 50, 55, 60, 50, 45, 40, 35, 30]
    price_changes = [0.01, 0.02, 0.03, 0.04, 0.05, -0.01, -0.02, -0.03, -0.04, -0.05]
    
    result = walk_forward_validate(
        sri_values,
        price_changes,
        min_train_weeks=8
    )
    
    # Should be flagged as unreliable
    assert result["is_reliable"] == False
    assert result["n_folds"] == 0
    assert result["directional_hit_rate"] is None
    assert result["out_of_sample_r2"] is None
    assert result["mae"] is None


def test_walk_forward_exactly_minimum_data():
    """Test edge case with exactly minimum required data."""
    # 9 data points (min_train_weeks + 1 = 9)
    sri_values = list(range(30, 39, 1))
    price_changes = [0.01 * (x - 50) for x in sri_values]
    
    result = walk_forward_validate(
        sri_values,
        price_changes,
        min_train_weeks=8
    )
    
    # Should have exactly 1 fold
    assert result["n_folds"] == 1
    # With only 1 fold, should be unreliable
    assert result["is_reliable"] == False


def test_walk_forward_mismatched_lengths():
    """Test that mismatched input lengths raise an error."""
    sri_values = [40, 45, 50, 55, 60]
    price_changes = [0.01, 0.02, 0.03]  # Different length
    
    with pytest.raises(ValueError, match="must have same length"):
        walk_forward_validate(sri_values, price_changes)


def test_walk_forward_with_nan_values():
    """Test that NaN values are handled gracefully."""
    np.random.seed(456)
    n_points = 20
    
    sri_values = np.linspace(30, 70, n_points)
    price_changes = 0.01 * (sri_values - 50) + np.random.normal(0, 0.002, n_points)
    
    # Insert some NaN values
    sri_values[5] = np.nan
    price_changes[10] = np.nan
    
    result = walk_forward_validate(
        sri_values.tolist(),
        price_changes.tolist(),
        min_train_weeks=8
    )
    
    # Should handle NaN by skipping those folds
    # May have fewer folds but should not crash
    assert result["n_folds"] >= 0
    assert isinstance(result["is_reliable"], bool)


def test_walk_forward_inverse_relationship():
    """Test that inverse relationships (high SRI -> low prices) are captured."""
    np.random.seed(789)
    n_points = 20
    
    sri_values = np.linspace(30, 70, n_points)
    # Price changes decrease with SRI (inverse relationship)
    price_changes = -0.01 * (sri_values - 50) + np.random.normal(0, 0.002, n_points)
    
    result = walk_forward_validate(
        sri_values.tolist(),
        price_changes.tolist(),
        min_train_weeks=8
    )
    
    # Should have enough folds
    assert result["n_folds"] >= 8
    assert result["is_reliable"] == True
    
    # Directional hit rate should still be high (capturing inverse relationship)
    assert result["directional_hit_rate"] > 0.7


def test_walk_forward_constant_values():
    """Test behavior with constant price changes."""
    sri_values = list(range(30, 50, 1))
    price_changes = [0.01] * len(sri_values)  # Constant positive
    
    result = walk_forward_validate(
        sri_values,
        price_changes,
        min_train_weeks=8
    )
    
    # Should handle constant values
    assert result["n_folds"] >= 8
    # Directional hit rate should be high (all predictions should be positive)
    assert result["directional_hit_rate"] > 0.8


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
