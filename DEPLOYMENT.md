# Deployment Guide

This project deploys as two services:

- Backend: FastAPI on Railway, rooted at `backend`
- Frontend: Next.js on Vercel, rooted at `frontend`

## 1. Prepare Supabase

1. Create or open your Supabase project.
2. Run `backend/schema.sql` in the Supabase SQL editor.
3. Keep these values ready:
   - `SUPABASE_URL`
   - `SUPABASE_KEY`

Use the service role key only on Railway. Do not expose it in Vercel.

## 2. Deploy Backend to Railway

1. Create a new Railway project from the GitHub repository.
2. Set the service root directory to `backend`.
3. Railway should pick up `backend/railway.toml`.
4. Set these Railway variables:

```env
WEATHERAI_KEY=wai_your_key
OPEN_METEO_BASE=https://archive-api.open-meteo.com/v1/archive
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_service_role_key
ALLOWED_ORIGINS=https://your-vercel-app.vercel.app
RATE_LIMIT_DEFAULT=120/min
RATE_LIMIT_HEAVY=60/min
RATE_LIMIT_TREES_ANALYZE=5/hour
```

Optional, but recommended for production if you use multiple Railway replicas:

```env
REDIS_URL=redis://...
```

5. Deploy the Railway service.
6. Open the generated Railway domain and confirm:

```text
https://your-railway-backend.up.railway.app/health
```

Expected response:

```json
{"status":"ok","version":"1.0.0"}
```

## 3. Deploy Frontend to Vercel

1. Import the same GitHub repository in Vercel.
2. Set the root directory to `frontend`.
3. Framework preset should be Next.js.
4. Set this Vercel environment variable:

```env
NEXT_PUBLIC_API_URL=https://your-railway-backend.up.railway.app
```

5. Deploy the Vercel project.
6. Copy the final Vercel production URL.

## 4. Update Railway CORS

After Vercel gives you the production URL, update Railway:

```env
ALLOWED_ORIGINS=https://your-vercel-app.vercel.app
```

If you also want local development to keep working against the deployed backend:

```env
ALLOWED_ORIGINS=https://your-vercel-app.vercel.app,http://localhost:3000
```

Redeploy or restart the Railway backend after changing this value.

## 5. Smoke Tests

Backend:

```text
GET https://your-railway-backend.up.railway.app/health
GET https://your-railway-backend.up.railway.app/api/counties
GET https://your-railway-backend.up.railway.app/api/dashboard?county=Nairobi
```

Frontend:

1. Open the Vercel URL.
2. Visit Dashboard.
3. Switch counties.
4. Visit Risk.
5. Switch county and crop.
6. Confirm the browser console has no CORS errors.

## Production Notes

- Railway holds all secret keys: WeatherAI, Supabase, and Redis.
- Vercel only gets `NEXT_PUBLIC_API_URL`.
- Per-IP rate limits are enabled by default.
- Redis is optional locally, but recommended in production if Railway has more than one backend instance.
- The first request for a county can still take a moment because it may call WeatherAI and Open-Meteo. Repeat requests are cached.
