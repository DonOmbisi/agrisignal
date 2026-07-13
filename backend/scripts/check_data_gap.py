"""
SQL queries to check data gaps in weather_snapshots and risk_scores tables.
Run these in your Supabase SQL editor or via psql.
"""

# Query 1: Check weather_snapshots for Nairobi (last 60 days)
"""
SELECT 
    snapshot_date,
    COUNT(*) as row_count,
    AVG(temp_max) as avg_temp,
    AVG(rainfall_mm) as avg_rainfall,
    AVG(wind_kmh) as avg_wind
FROM weather_snapshots
WHERE county = 'Nairobi'
    AND snapshot_date >= CURRENT_DATE - INTERVAL '60 days'
GROUP BY snapshot_date
ORDER BY snapshot_date DESC;
"""

# Query 2: Check risk_scores for Nairobi-Tea (last 60 days)
"""
SELECT 
    score_date,
    COUNT(*) as row_count,
    AVG(supply_risk) as avg_supply_risk,
    AVG(logistics_risk) as avg_logistics_risk
FROM risk_scores
WHERE county = 'Nairobi'
    AND crop = 'Tea'
    AND score_date >= CURRENT_DATE - INTERVAL '60 days'
GROUP BY score_date
ORDER BY score_date DESC;
"""

# Query 3: Weekly counts for weather_snapshots
"""
SELECT 
    DATE_TRUNC('week', snapshot_date) as week_start,
    COUNT(*) as row_count
FROM weather_snapshots
WHERE county = 'Nairobi'
    AND snapshot_date >= CURRENT_DATE - INTERVAL '60 days'
GROUP BY DATE_TRUNC('week', snapshot_date)
ORDER BY week_start DESC;
"""

# Query 4: Weekly counts for risk_scores (Nairobi-Tea)
"""
SELECT 
    DATE_TRUNC('week', score_date) as week_start,
    COUNT(*) as row_count
FROM risk_scores
WHERE county = 'Nairobi'
    AND crop = 'Tea'
    AND score_date >= CURRENT_DATE - INTERVAL '60 days'
GROUP BY DATE_TRUNC('week', score_date)
ORDER BY week_start DESC;
"""

print("Run the SQL queries above in your Supabase SQL editor to check for data gaps.")
