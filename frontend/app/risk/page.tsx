"use client";

import { useCallback, useEffect, useState } from "react";

import { AnalystNote } from "@/components/AnalystNote";
import { CountySelector } from "@/components/CountySelector";
import { CropSelector } from "@/components/CropSelector";
import { ErrorState } from "@/components/ErrorState";
import { RiskGauges } from "@/components/RiskGauges";
import { RiskTrendChart } from "@/components/RiskTrendChart";
import { SkeletonCard, SkeletonChart } from "@/components/SkeletonLoader";
import { getCounties, getRisk, getRiskHistory } from "@/lib/api";
import type { RiskHistoryDay, RiskResponse } from "@/types/risk";

export default function RiskPage() {
  const [county, setCounty] = useState("Nairobi");
  const [crop, setCrop] = useState("Tea");
  const [counties, setCounties] = useState<string[]>([]);
  const [risk, setRisk] = useState<RiskResponse | null>(null);
  const [history, setHistory] = useState<RiskHistoryDay[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError("");
    try {
      const [r, h] = await Promise.all([
        getRisk(county, crop, signal),
        getRiskHistory(county, crop, 30, signal),
      ]);
      setRisk(r);
      setHistory(h);
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Failed to load risk data");
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [county, crop]);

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
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-primary">Crop Risk Intelligence</h1>
        <p className="text-sm text-gray-500">Multi-factor Z-score supply &amp; price model</p>
      </div>

      <div className="mb-6 flex flex-col gap-4 sm:flex-row">
        <CropSelector value={crop} onChange={setCrop} />
        {counties.length > 0 && (
          <CountySelector counties={counties} value={county} onChange={setCounty} />
        )}
      </div>

      {error && <ErrorState message={error} onRetry={() => load()} />}

      {loading && !risk && (
        <div className="space-y-6">
          <SkeletonCard />
          <SkeletonChart />
        </div>
      )}

      {risk && (
        <div className="space-y-6">
          <RiskGauges current={risk.current} priceDataSource={risk.price_data_source} />
          <RiskTrendChart forecast={risk.trend} history={history} />
          <AnalystNote note={risk.analyst_note} label="Crop-Specific Analyst Note" />
          <p className="text-xs leading-relaxed text-gray-500">
            <strong>Methodology:</strong> Supply Risk Index (SRI) combines drought, temperature,
            wind, and flood factors via Z-score normalization against a 30-day Open-Meteo historical
            baseline, weighted per crop. Price Pressure Signal uses OLS regression of lagged SRI
            against 7-day-forward commodity price changes when sufficient history exists (confidence
            from R2). Data sources: WeatherAI forecast API, Open-Meteo Historical Archive.
            Price data provenance: Coffee, Tea, and Maize use World Bank Pink Sheet data (real market data).
            Avocado, Cut Flowers, French Beans, and Macadamia use synthetic demo data pending licensed price feeds.
            Confidence/reliability scoring is automatically suppressed for synthetic-data crops regardless of statistical fit.
          </p>
        </div>
      )}
    </div>
  );
}
