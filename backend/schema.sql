-- AgriSignal Database Schema
-- Run in Supabase SQL Editor on first deploy

CREATE TABLE IF NOT EXISTS regions (
  id              SERIAL PRIMARY KEY,
  region_id       TEXT UNIQUE NOT NULL,
  name            TEXT NOT NULL,
  country_code    TEXT NOT NULL,
  admin_level     TEXT NOT NULL,
  parent_region_id TEXT,
  lat             FLOAT NOT NULL,
  lon             FLOAT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_regions_country
  ON regions (country_code);
CREATE INDEX IF NOT EXISTS idx_regions_parent
  ON regions (parent_region_id);

CREATE TABLE IF NOT EXISTS weather_snapshots (
  id            BIGSERIAL,
  county        TEXT NOT NULL,
  snapshot_date DATE NOT NULL,
  lat           FLOAT NOT NULL,
  lon           FLOAT NOT NULL,
  temp_max      FLOAT,
  temp_min      FLOAT,
  temp_mean     FLOAT,
  rainfall_mm   FLOAT,
  wind_kmh      FLOAT,
  humidity_pct  FLOAT,
  uv_index      FLOAT,
  raw_json      JSONB,
  created_at    TIMESTAMPTZ DEFAULT NOW(),
  PRIMARY KEY (id),
  UNIQUE (county, snapshot_date)
);
CREATE INDEX IF NOT EXISTS idx_weather_snapshots_date
  ON weather_snapshots (snapshot_date DESC);
CREATE INDEX IF NOT EXISTS idx_weather_snapshots_county_date
  ON weather_snapshots (county, snapshot_date DESC);

CREATE TABLE IF NOT EXISTS risk_scores (
  id              BIGSERIAL,
  score_date      DATE NOT NULL,
  county          TEXT NOT NULL,
  crop            TEXT NOT NULL,
  supply_risk     FLOAT,
  logistics_risk  FLOAT,
  price_signal    FLOAT,
  drought_zscore  FLOAT,
  temp_zscore     FLOAT,
  wind_zscore     FLOAT,
  confidence      FLOAT,
  PRIMARY KEY (id),
  UNIQUE (score_date, county, crop)
);
CREATE INDEX IF NOT EXISTS idx_risk_scores_date
  ON risk_scores (score_date DESC);
CREATE INDEX IF NOT EXISTS idx_risk_scores_county_crop_date
  ON risk_scores (county, crop, score_date DESC);

CREATE TABLE IF NOT EXISTS commodity_prices (
  id            BIGSERIAL,
  price_date    DATE NOT NULL,
  commodity     TEXT NOT NULL,
  price_usd     FLOAT NOT NULL,
  source        TEXT,
  PRIMARY KEY (id),
  UNIQUE (price_date, commodity)
);
CREATE INDEX IF NOT EXISTS idx_commodity_prices_commodity_date
  ON commodity_prices (commodity, price_date DESC);

CREATE TABLE IF NOT EXISTS tree_analyses (
  id                    BIGSERIAL,
  analysis_id           TEXT UNIQUE NOT NULL,
  farmer_id             TEXT,
  county                TEXT,
  crop_type             TEXT,
  land_acres            FLOAT,
  total_tree_count      INT,
  density_per_acre      FLOAT,
  canopy_coverage_pct   FLOAT,
  healthy_count         INT,
  needs_care_count      INT,
  needs_replacement_count INT,
  confidence_score      FLOAT,
  observations          JSONB,
  recommendations       JSONB,
  original_image_url    TEXT,
  overlay_image_url     TEXT,
  yield_impact_pct      FLOAT,
  created_at            TIMESTAMPTZ DEFAULT NOW(),
  PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS regression_coefficients (
  id          BIGSERIAL,
  crop        TEXT NOT NULL,
  beta_0      FLOAT,
  beta_sri    FLOAT,
  beta_sri_lag1 FLOAT,
  r_squared   FLOAT,
  updated_at  TIMESTAMPTZ DEFAULT NOW(),
  PRIMARY KEY (id),
  UNIQUE (crop)
);

CREATE TABLE IF NOT EXISTS regression_validation_metrics (
  id                  BIGSERIAL,
  county              TEXT NOT NULL,
  crop                TEXT NOT NULL,
  fitted_at           TIMESTAMPTZ DEFAULT NOW(),
  out_of_sample_r2    FLOAT,
  directional_hit_rate FLOAT,
  mae                 FLOAT,
  n_folds             INT,
  is_reliable         BOOLEAN DEFAULT FALSE,
  used_pooled_model   BOOLEAN DEFAULT FALSE,
  PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS idx_regression_validation_county_crop
  ON regression_validation_metrics (county, crop, fitted_at DESC);

CREATE TABLE IF NOT EXISTS climate_zones (
  zone_code    TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  description  TEXT
);

CREATE TABLE IF NOT EXISTS crop_climate_sensitivity (
  id              SERIAL PRIMARY KEY,
  crop            TEXT NOT NULL,
  climate_zone    TEXT NOT NULL REFERENCES climate_zones(zone_code),
  drought_weight  FLOAT NOT NULL,
  temp_weight     FLOAT NOT NULL,
  wind_weight     FLOAT NOT NULL,
  flood_weight    FLOAT NOT NULL,
  UNIQUE (crop, climate_zone)
);
CREATE INDEX IF NOT EXISTS idx_crop_climate_sensitivity_crop
  ON crop_climate_sensitivity (crop);

ALTER TABLE regions ADD COLUMN IF NOT EXISTS climate_zone TEXT REFERENCES climate_zones(zone_code);
