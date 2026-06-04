const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const CLIENT_CACHE_TTL_MS = 5 * 60 * 1000;
const clientCache = new Map<string, { expiresAt: number; value: unknown }>();

async function fetchApi<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `API error ${res.status}`);
  }
  return res.json();
}

async function fetchCachedApi<T>(path: string, options?: RequestInit): Promise<T> {
  const cached = clientCache.get(path);
  if (cached && cached.expiresAt > Date.now()) {
    return cached.value as T;
  }

  const value = await fetchApi<T>(path, options);
  if (!options?.signal?.aborted) {
    clientCache.set(path, {
      expiresAt: Date.now() + CLIENT_CACHE_TTL_MS,
      value,
    });
  }
  return value;
}

export async function getCounties() {
  return fetchApi<{ name: string; lat: number; lon: number }[]>("/api/counties");
}

export async function getCrops() {
  return fetchApi<{ name: string }[]>("/api/crops");
}

export async function getDashboard(county: string, signal?: AbortSignal) {
  return fetchCachedApi<import("@/types/risk").DashboardResponse>(
    `/api/dashboard?county=${encodeURIComponent(county)}`,
    { signal }
  );
}

export async function getCurrentWeather(county: string) {
  return fetchApi<import("@/types/weather").CurrentWeather>(
    `/api/weather/current?county=${encodeURIComponent(county)}`
  );
}

export async function getForecast(county: string, days = 7) {
  return fetchApi<import("@/types/weather").ForecastDay[]>(
    `/api/weather/forecast?county=${encodeURIComponent(county)}&days=${days}`
  );
}

export async function getRisk(county: string, crop: string, signal?: AbortSignal) {
  return fetchCachedApi<import("@/types/risk").RiskResponse>(
    `/api/risk?county=${encodeURIComponent(county)}&crop=${encodeURIComponent(crop)}`,
    { signal }
  );
}

export async function getRiskHistory(
  county: string,
  crop: string,
  days = 30,
  signal?: AbortSignal
) {
  return fetchCachedApi<import("@/types/risk").RiskHistoryDay[]>(
    `/api/risk/history?county=${encodeURIComponent(county)}&crop=${encodeURIComponent(crop)}&days=${days}`,
    { signal }
  );
}

export async function analyzeTrees(formData: FormData) {
  const res = await fetch(`${API_URL}/api/trees/analyze`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Upload failed ${res.status}`);
  }
  return res.json() as Promise<import("@/types/trees").TreeAnalysisResult>;
}

export async function getTreeHistory(county?: string, farmerId?: string) {
  const params = new URLSearchParams();
  if (county) params.set("county", county);
  if (farmerId) params.set("farmerId", farmerId);
  const q = params.toString();
  return fetchApi<import("@/types/trees").TreeHistoryItem[]>(
    `/api/trees/history${q ? `?${q}` : ""}`
  );
}
