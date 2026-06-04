"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import type { RiskHistoryDay, RiskTrendDay } from "@/types/risk";
import { formatDate } from "@/lib/utils";

interface RiskTrendChartProps {
  forecast: RiskTrendDay[];
  history: RiskHistoryDay[];
}

export function RiskTrendChart({ forecast, history }: RiskTrendChartProps) {
  const histData = history.map((h) => ({
    date: h.date,
    label: formatDate(h.date),
    supply_risk: h.supply_risk,
    logistics_risk: h.logistics_risk,
    price_scaled: ((h.price_signal + 1) / 2) * 100,
    type: "history" as const,
  }));

  const fcData = forecast.map((f) => ({
    date: f.date,
    label: formatDate(f.date),
    supply_risk: f.supply_risk,
    logistics_risk: f.logistics_risk,
    price_scaled: ((f.price_signal_proxy + 1) / 2) * 100,
    type: "forecast" as const,
  }));

  const todayLabel = fcData[0]?.label || "Today";
  const data = [...histData, ...fcData];

  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <h3 className="mb-4 text-lg font-semibold text-primary">Risk Trend (30d History + 7d Forecast)</h3>
      <ResponsiveContainer width="100%" height={320}>
        <AreaChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
          <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
          <Tooltip />
          <Legend />
          <ReferenceLine x={todayLabel} stroke="#1B4332" strokeDasharray="4 4" label="Today" />
          <Area
            type="monotone"
            dataKey="supply_risk"
            stroke="#DC2626"
            fill="#DC2626"
            fillOpacity={0.3}
            name="Supply Risk"
          />
          <Area
            type="monotone"
            dataKey="logistics_risk"
            stroke="#D97706"
            fill="#D97706"
            fillOpacity={0.3}
            name="Logistics Risk"
          />
          <Area
            type="monotone"
            dataKey="price_scaled"
            stroke="#2563EB"
            fill="#2563EB"
            fillOpacity={0.2}
            name="Price Signal (scaled)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
