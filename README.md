# AgriSignal

**Weather-Driven Agricultural Market Intelligence** for Kenya's export crop sector. AgriSignal combines hyperlocal weather forecasts, statistical Z-score risk modeling, and econometric price signals to deliver actionable intelligence for tea, coffee, cut flowers, avocado, French beans, and macadamia markets.

![Next.js](https://img.shields.io/badge/Next.js-14-black)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-336791)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-black)
![Railway](https://img.shields.io/badge/Deploy-Railway-0B0D0E)

---

## Architecture

```
Next.js 14 (Vercel)
    -> FastAPI Backend (Railway)
        -> WeatherAI API (server-side only)
        -> Open-Meteo Archive (30d baseline)
        -> Supabase PostgreSQL
```

Three-tier architecture:
1. **Frontend** - Next.js 14 App Router, Tailwind, Recharts (Vercel)
2. **Backend** - FastAPI quant engine with APScheduler jobs (Railway)
3. **Database** - Supabase PostgreSQL tables with date/county/crop indexes

The frontend **never** calls WeatherAI directly. All weather and tree analysis requests are proxied through the FastAPI backend.

---

## Risk Model Summary

AgriSignal computes a multi-factor Supply Risk Index (SRI) by normalizing drought, temperature, wind, and flood factors as Z-scores against a 30-day Open-Meteo historical baseline, then weighting by crop-specific sensitivities. Logistics Risk Index (LRI) uses hourly precipitation intensity and wind disruption. Price Pressure Signal comes from weekly OLS regression of lagged SRI against 7-day-forward commodity price changes.

### Walk-Forward Validation

**Why walk-forward validation replaced in-sample R²:**

The original implementation reported in-sample R² as "confidence," which measures how well the model fits historical data but does not indicate predictive skill. With limited weekly observations per county-crop pair, in-sample R² can appear deceptively good while having no real forecasting value.

**Current approach:**

- **Expanding-window cross-validation**: Fit on weeks 1..N (minimum 8 weeks), predict week N+1, slide forward, repeat
- **Out-of-sample metrics**: Directional hit rate (primary judge-legible metric), out-of-sample R², MAE
- **Reliability threshold**: Models with fewer than 8 walk-forward folds are flagged as unreliable
- **Pooling**: When a single county-crop pair lacks sufficient data, the system pools data across counties sharing the same crop and selects the better-performing model (per-pair vs pooled) empirically

**Confidence displayed in UI:**

- **Reliable models**: Shows directional accuracy (e.g., "75% accuracy") based on out-of-sample performance
- **Unreliable models**: Shows "Low confidence: insufficient history (N samples)" warning
- **Pooled models**: Indicates when regional pooling was used

---

## Multi-Region & Multi-Crop Architecture

AgriSignal now supports expansion beyond Kenya through a database-backed regions system and pluggable price sources.

### Regions Table

The hardcoded `config/counties.py` has been replaced with a database-backed `regions` table:

- **region_id**: Unique identifier (e.g., "KE_NAIROBI", "ET_SIDAMA")
- **name**: Human-readable name
- **country_code**: ISO country code (e.g., "KE", "ET", "CO")
- **admin_level**: Administrative level (county, zone, department)
- **parent_region_id**: For hierarchical regions
- **lat, lon**: Coordinates for weather API
- **climate_zone**: Köppen climate zone code (e.g., "Aw", "Cfb")

**Backward compatibility**: The `/api/counties` endpoint remains functional and now queries the regions table for Kenyan regions, with fallback to hardcoded config.

### Climate Zone-Based Crop Sensitivities

Crop risk sensitivity weights are now keyed by (crop, climate_zone) instead of being hardcoded per crop:

- **climate_zones**: Reference table of Köppen climate codes
- **crop_climate_sensitivity**: Maps crops to climate zones with specific weights
- **Benefits**: Same crop can have different risk profiles in different climates
- **Fallback**: System falls back to hardcoded config if database unavailable

**Example**: Coffee in highland climate (Cfb) may have different temperature sensitivity than in tropical savanna (Aw).

### Pluggable Price Sources

Price data is now fetched through a pluggable interface, enabling multiple data providers:

**Extension point**: Implement `PriceSource` interface in `services/price_sources.py` for new providers.

**Available sources**:
- **KenyanPriceSource**: Uses existing Supabase `commodity_prices` table for Kenyan crops
- **WorldBankPinkSheetSource**: Fetches global commodity prices from World Bank API

**Source selection logic**:
1. Kenyan regions (KE_*) → Kenyan price source
2. Non-Kenyan regions → World Bank Pink Sheet (if crop available)
3. Fallback to Kenyan source if World Bank doesn't support the crop

### Pilot Expansions

**Ethiopia Coffee (Sidama)**:
- Region: ET_SIDAMA (Sidama Zone, Ethiopia)
- Climate: Cfb (Highland)
- Price source: World Bank Pink Sheet (PCOFFOTM)
- Proves: (crop, zone) re-keying works for non-Kenyan regions

**Colombia Coffee (Antioquia)**:
- Region: CO_ANTIOQUIA (Antioquia Department, Colombia)
- Climate: Cfb (Andean highland)
- Price source: World Bank Pink Sheet
- Proves: Multiple coffee regions with different climates

**Maize (New Crop)**:
- Added to config/crops.py with reasonable first-pass sensitivity profile
- Climate-specific sensitivities in database
- Price source: World Bank Pink Sheet (PMAIZMT)
- Proves: Sector expansion path works

### Migration Steps

To enable the new architecture:

1. **Run schema migration**:
   ```sql
   -- Run backend/schema.sql in Supabase SQL Editor
   -- This creates regions, climate_zones, crop_climate_sensitivity tables
   ```

2. **Backfill existing Kenyan data**:
   ```bash
   cd backend
   python -m scripts.migrate_to_regions
   ```

3. **Add pilot regions**:
   ```bash
   python -m scripts.add_pilot_regions
   ```

4. **Test new endpoints**:
   ```bash
   # List all regions
   GET /api/regions
   
   # List Kenyan regions only
   GET /api/regions?country_code=KE
   
   # Test Ethiopia coffee risk
   GET /api/risk?county=Sidama&crop=Coffee
   
   # Test maize risk
   GET /api/risk?county=Nairobi&crop=Maize
   ```

### Extension Points

**Add new regions**:
1. Insert into `regions` table with appropriate climate_zone
2. Add crop sensitivities to `crop_climate_sensitivity` if needed
3. System automatically uses climate-specific weights

**Add new price source**:
1. Implement `PriceSource` interface in `services/price_sources.py`
2. Add to `PRICE_SOURCES` registry
3. Update `get_default_price_source()` logic if needed

**Add new crop**:
1. Add to `config/crops.py` with base configuration
2. Add climate-specific sensitivities to `crop_climate_sensitivity` table
3. Configure price source mapping
4. No code changes needed in risk model (uses database lookups)

---

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Supabase project (optional for local dev; required for history/regression)

### Backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # Add your keys
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # Set NEXT_PUBLIC_API_URL
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### Database

Run `backend/schema.sql` in the Supabase SQL Editor, then seed commodity prices:

```bash
cd backend
python -m scripts.seed_prices
```

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description |
|----------|-------------|
| `WEATHERAI_KEY` | WeatherAI API key (server-side only) |
| `OPEN_METEO_BASE` | Open-Meteo archive URL |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase service role key |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins |
| `REDIS_URL` | Optional Redis URL for shared cache/rate limits across workers |
| `RATE_LIMIT_DEFAULT` | Per-IP default API limit, e.g. `120/min` |
| `RATE_LIMIT_HEAVY` | Per-IP limit for weather/risk/dashboard routes, e.g. `60/min` |
| `RATE_LIMIT_TREES_ANALYZE` | Per-IP tree analysis limit, e.g. `5/hour` |

### Frontend (`frontend/.env.local`)

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | FastAPI backend URL |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/counties` | List counties with coordinates |
| GET | `/api/crops` | List crops with config |
| GET | `/api/weather/current?county=` | Current weather conditions |
| GET | `/api/weather/forecast?county=&days=7` | 7-day forecast |
| GET | `/api/risk?county=&crop=` | Full quant risk model output |
| GET | `/api/risk/history?county=&crop=&days=30` | Historical risk scores |
| GET | `/api/dashboard?county=` | Dashboard aggregate |
| POST | `/api/trees/analyze` | Tree canopy analysis (multipart) |
| GET | `/api/trees/history?county=&farmerId=` | Past tree analyses |

Default production rate limits are per client IP: normal API routes `120/min`, weather/risk/dashboard routes `60/min`, and `/api/trees/analyze` `5/hour`. If `REDIS_URL` is configured, limits are shared across app workers; otherwise they use per-process memory.

---

## Scheduled Jobs

| Job | Schedule | Description |
|-----|----------|-------------|
| Daily Weather Fetch | 06:00 EAT (03:00 UTC) | Snapshots + risk scores for all county-crop pairs |
| Weekly Regression | Sunday 02:00 UTC | OLS fit of SRI to price change, upsert coefficients |

---

## Deployment

For the full Railway + Vercel checklist, see [DEPLOYMENT.md](DEPLOYMENT.md).

### Railway (Backend)

1. Create a new Railway project from this repo, set root to `/backend`
2. Add environment variables from `.env.example`
3. Deploy - uses `Procfile` and `railway.toml`
4. Note the public URL for frontend config

### Vercel (Frontend)

1. Import repo, set root directory to `/frontend`
2. Set `NEXT_PUBLIC_API_URL` to your Railway backend URL
3. Deploy

### Supabase

1. Create project
2. Run `backend/schema.sql`
3. Run `python -m scripts.seed_prices` with service key configured
4. Add `SUPABASE_URL` and `SUPABASE_KEY` to Railway

---

## License

Technical assessment submission for [WeatherAI](https://weather-ai.co).
