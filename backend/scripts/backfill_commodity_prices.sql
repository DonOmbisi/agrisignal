-- SQL queries to backfill commodity prices from World Bank Pink Sheet
-- Run these queries in your Supabase SQL editor

-- Note: World Bank Pink Sheet data needs to be fetched via their API first
-- The Python script would fetch this data and insert it, but due to import issues,
-- we'll provide the SQL structure and you can manually insert the data

-- Table structure for commodity_prices (should already exist)
-- CREATE TABLE IF NOT EXISTS commodity_prices (
--     id BIGSERIAL PRIMARY KEY,
--     commodity TEXT NOT NULL,
--     price_date DATE NOT NULL,
--     price_usd DECIMAL(10, 2),
--     source TEXT,
--     region TEXT,
--     created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
--     updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
--     UNIQUE(commodity, price_date, region)
-- );

-- Example insert statements for World Bank Pink Sheet data
-- You would fetch the actual data from World Bank API and insert it like this:

-- Coffee (PCOFFOTM - Coffee, Other Mild Arabica)
-- INSERT INTO commodity_prices (commodity, price_date, price_usd, source, region)
-- VALUES 
--     ('coffee', '2025-07-01', 4.50, 'world_bank_pink_sheet', 'global'),
--     ('coffee', '2025-08-01', 4.65, 'world_bank_pink_sheet', 'global'),
--     -- ... add more months
-- ON CONFLICT (commodity, price_date, region) DO UPDATE SET
--     price_usd = EXCLUDED.price_usd,
--     updated_at = NOW();

-- Tea (PTEAUS - Tea, Auction, Kenya)
-- INSERT INTO commodity_prices (commodity, price_date, price_usd, source, region)
-- VALUES 
--     ('tea', '2025-07-01', 2.80, 'world_bank_pink_sheet', 'global'),
--     ('tea', '2025-08-01', 2.95, 'world_bank_pink_sheet', 'global'),
--     -- ... add more months
-- ON CONFLICT (commodity, price_date, region) DO UPDATE SET
--     price_usd = EXCLUDED.price_usd,
--     updated_at = NOW();

-- Maize (PMAIZMT - Maize)
-- INSERT INTO commodity_prices (commodity, price_date, price_usd, source, region)
-- VALUES 
--     ('maize', '2025-07-01', 0.25, 'world_bank_pink_sheet', 'global'),
--     ('maize', '2025-08-01', 0.26, 'world_bank_pink_sheet', 'global'),
--     -- ... add more months
-- ON CONFLICT (commodity, price_date, region) DO UPDATE SET
--     price_usd = EXCLUDED.price_usd,
--     updated_at = NOW();

-- Query to check current commodity prices
SELECT 
    commodity,
    COUNT(*) as record_count,
    MIN(price_date) as earliest_date,
    MAX(price_date) as latest_date,
    AVG(price_usd) as avg_price
FROM commodity_prices
GROUP BY commodity
ORDER BY commodity;

-- Crops without World Bank Pink Sheet coverage:
-- - Avocado (not available in Pink Sheet)
-- - Cut Flowers (not available in Pink Sheet)  
-- - French Beans (not available in Pink Sheet)
-- - Macadamia (not available in Pink Sheet)
-- These crops need Kenyan domestic price data or alternative sources
