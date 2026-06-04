"use client";

import { useCallback, useEffect, useState } from "react";

import { AnalystNote } from "@/components/AnalystNote";
import { CountySelector } from "@/components/CountySelector";
import { ErrorState } from "@/components/ErrorState";
import { ForecastChart } from "@/components/ForecastChart";
import { MarketPulseBanner } from "@/components/MarketPulseBanner";
import { SkeletonCard, SkeletonChart } from "@/components/SkeletonLoader";
import { WeatherCard } from "@/components/WeatherCard";
import { getCounties, getDashboard } from "@/lib/api";
import type { DashboardResponse } from "@/types/risk";

export default function DashboardPage() {
  const [county, setCounty] = useState("Nairobi");
  const [counties, setCounties] = useState<string[]>([]);
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError("");
    try {
      const dash = await getDashboard(county, signal);
      setData(dash);
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Failed to load dashboard");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [county]);

  useEffect(() => {
    getCounties()
      .then((c) => setCounties(c.map((x) => x.name)))
      .catch(() =>
        setCounties([
          "Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Nyeri",
          "Meru", "Bomet", "Kirinyaga", "Nyandarua", "Kericho", "Murang'a",
        ])
      );
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-primary">Market Overview</h1>
          <p className="text-sm text-gray-500">Weather-driven export crop intelligence</p>
        </div>
        {counties.length > 0 && (
          <CountySelector counties={counties} value={county} onChange={setCounty} />
        )}
      </div>

      {error && <ErrorState message={error} onRetry={() => load()} />}

      {loading && !data && (
        <div className="space-y-6">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonChart />
        </div>
      )}

      {data && (
        <div className="space-y-6">
          <MarketPulseBanner alerts={data.crop_risks} />

          <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-primary">
                {data.weather.county} - Current Conditions
              </h2>
              <span className="text-2xl">{weatherIcon(data.weather.condition)}</span>
            </div>
            <WeatherCard weather={data.weather} />
          </div>

          {data.weather.ai_summary && (
            <AnalystNote note={data.weather.ai_summary} />
          )}

          {data.weather.forecast?.length > 0 && (
            <ForecastChart forecast={data.weather.forecast} />
          )}
        </div>
      )}
    </div>
  );
}

function weatherIcon(condition: string): string {
  const c = condition.toLowerCase();
  if (c.includes("rain")) return "RAIN";
  if (c.includes("cloud")) return "CLOUD";
  if (c.includes("clear") || c.includes("sun")) return "SUN";
  if (c.includes("storm")) return "STORM";
  return "FAIR";
}
