# AgriSignal

**Weather-Driven Agricultural Market Intelligence** for Kenya's export crop sector. AgriSignal combines hyperlocal weather forecasts, statistical Z-score risk modeling, and econometric price signals to deliver actionable intelligence for tea, coffee, cut flowers, avocado, French beans, and macadamia markets.

![Next.js](https://img.shields.io/badge/Next.js-14-black)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-336791)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-black)
![Railway](https://img.shields.io/badge/Deploy-Railway-0B0D0E)

**Live Demo:** _[Add Vercel URL]_  
**Backend API:** _[Add Railway URL]_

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

AgriSignal computes a multi-factor Supply Risk Index (SRI) by normalizing drought, temperature, wind, and flood factors as Z-scores against a 30-day Open-Meteo historical baseline, then weighting by crop-specific sensitivities. Logistics Risk Index (LRI) uses hourly precipitation intensity and wind disruption. Price Pressure Signal comes from weekly OLS regression of lagged SRI against 7-day-forward commodity price changes, with model R2 as confidence.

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

## Screenshots

_Add dashboard, risk intelligence, and farm analysis screenshots after deployment._

---

## License

Technical assessment submission for [WeatherAI](https://weather-ai.co).
