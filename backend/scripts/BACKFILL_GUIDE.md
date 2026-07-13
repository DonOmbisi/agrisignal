# AgriSignal Historical Data Backfill Guide

## Summary of Completed Work

### 1. Fixed daily_fetch_job.py Error Handling ✅
- Added comprehensive logging at county and crop levels
- Errors now log with `exc_info=True` for full stack traces
- Job continues to next county/crop on failure instead of stopping entirely
- Added INFO logs for successful operations to track job progress

**Changes in `jobs/daily_fetch_job.py`:**
- County-level: Logs coordinates, weather fetch status, snapshot storage
- Crop-level: Logs risk model computation start/success/failure
- Error handling: Uses `logger.error()` with `exc_info=True` for debugging

### 2. Created Backfill Scripts ✅

#### Weather Backfill: `scripts/backfill_historical_weather.py`
- Fetches 12 months of historical weather from Open-Meteo Archive API
- Supports all regions in the database (Kenyan + pilot regions)
- Uses same Open-Meteo endpoint as baseline calculation
- Inserts into `weather_snapshots` table with idempotent upserts
- Rate-limited to 1 second between regions

**Requirements:**
```bash
pip install numpy httpx
```

**Run:**
```bash
cd backend
python scripts/backfill_historical_weather.py
```

#### Commodity Price Backfill: `scripts/backfill_commodity_prices.py`
- Fetches 12 months of historical prices from World Bank Pink Sheet
- Supports Coffee, Tea, Maize (crops with World Bank coverage)
- Uses existing `WorldBankPinkSheetSource` adapter
- Inserts into `commodity_prices` table with idempotent upserts

**Requirements:**
```bash
pip install supabase httpx
```

**Run:**
```bash
cd backend
python scripts/backfill_commodity_prices.py
```

### 3. Price Data Coverage Analysis ✅

**World Bank Pink Sheet Coverage:**
- ✅ Coffee (PCOFFOTM - Coffee, Other Mild Arabica)
- ✅ Tea (PTEAUS - Tea, Auction, Kenya)
- ✅ Maize (PMAIZMT - Maize)
- ❌ Avocado (not available in Pink Sheet)
- ❌ Cut Flowers (not available in Pink Sheet)
- ❌ French Beans (not available in Pink Sheet)
- ❌ Macadamia (not available in Pink Sheet)

**Alternative SQL Approach:**
- `scripts/backfill_commodity_prices.sql` provides manual SQL insert statements
- Can be run in Supabase SQL editor if Python script fails
- Requires manual data fetching from World Bank API

### 4. Removed Debug Logging ✅
- Cleaned up drought Z-score debug logging from `risk_model.py`
- Code is now production-ready

## Current Status

**Completed:**
- ✅ Fixed daily job error handling
- ✅ Created backfill scripts
- ✅ Analyzed price data coverage
- ✅ Removed debug logging

**Blocked by Dependencies:**
- ❌ Python backfill scripts require `numpy`, `supabase`, `httpx`
- ❌ Scripts fail with `ModuleNotFoundError` in current environment

## Alternative Approaches

### Option 1: Install Dependencies (Recommended)
```bash
cd backend
pip install numpy supabase httpx
python scripts/backfill_historical_weather.py
python scripts/backfill_commodity_prices.py
```

### Option 2: Manual SQL Backfill
Use the SQL queries in `scripts/backfill_commodity_prices.sql`:
1. Fetch data from World Bank Pink Sheet API manually
2. Insert using the provided SQL template
3. Run in Supabase SQL editor

### Option 3: Use Existing Backend API
The backend already has Open-Meteo integration. You could:
1. Manually trigger the daily job multiple times with different dates
2. Modify `daily_fetch_job.py` to accept a date parameter
3. Loop through historical dates programmatically

## Next Steps After Backfill

### 1. Verify Data
```sql
-- Check weather snapshots
SELECT county, COUNT(*), MIN(snapshot_date), MAX(snapshot_date)
FROM weather_snapshots
GROUP BY county;

-- Check commodity prices
SELECT commodity, COUNT(*), MIN(price_date), MAX(price_date)
FROM commodity_prices
GROUP BY commodity;
```

### 2. Run Regression Job
```bash
cd backend
python -m jobs.regression_job
```

### 3. Check Validation Metrics
```bash
curl "http://localhost:8000/api/risk?county=Nairobi&crop=Tea"
```

Expected: `validation_metrics` should be populated with:
- `out_of_sample_r2`
- `directional_hit_rate`
- `mae`
- `n_folds`
- `is_reliable`
- `used_pooled_model`

### 4. Report Results
Document the actual validation metrics achieved per crop/region:
- Nairobi-Tea: n_folds, is_reliable
- Nairobi-Coffee: n_folds, is_reliable
- Other crops with sufficient data

## Data Gap Impact on Validation

**Minimum Required:** 8 weekly folds for walk-forward validation

**Current Situation:**
- Nairobi has only 7 weather snapshots total
- 3-week gap (2026-06-15 to 2026-07-06)
- Insufficient for reliable validation

**After 12-Month Backfill:**
- ~365 days of weather data per region
- ~52 weekly observations
- Should meet 8-fold minimum for crops with price data

**Crops Without Price Data:**
- Avocado, Cut Flowers, French Beans, Macadamia
- Will need Kenyan domestic price sources
- May not achieve reliable validation without price history

## Files Modified

1. `jobs/daily_fetch_job.py` - Enhanced error handling and logging
2. `services/risk_model.py` - Removed debug logging
3. `scripts/backfill_historical_weather.py` - New backfill script
4. `scripts/backfill_commodity_prices.py` - New backfill script
5. `scripts/backfill_commodity_prices.sql` - Alternative SQL approach

## Recommendations

1. **Install dependencies** to run the Python backfill scripts
2. **Run weather backfill first** (prerequisite for risk scores)
3. **Run price backfill** for Coffee, Tea, Maize
4. **Trigger regression job** to compute validation metrics
5. **Document actual n_folds** achieved per crop/region
6. **For crops without price data**, report the gap honestly in submission
