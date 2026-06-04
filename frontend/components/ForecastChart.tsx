"use client";

import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastDay } from "@/types/weather";
import { formatDate } from "@/lib/utils";

interface ForecastChartProps {
  forecast: ForecastDay[];
}

export function ForecastChart({ forecast }: ForecastChartProps) {
  const data = forecast.map((d) => ({
    ...d,
    label: formatDate(d.date),
  }));

  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <h3 className="mb-4 text-lg font-semibold text-primary">7-Day Forecast</h3>
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
          <XAxis dataKey="label" tick={{ fontSize: 12 }} />
          <YAxis yAxisId="temp" tick={{ fontSize: 12 }} unit=" C" />
          <YAxis yAxisId="rain" orientation="right" tick={{ fontSize: 12 }} unit="mm" />
          <Tooltip />
          <Legend />
          <Line
            yAxisId="temp"
            type="monotone"
            dataKey="temp_max"
            stroke="#DC2626"
            name="Max C"
            dot={false}
            strokeWidth={2}
          />
          <Line
            yAxisId="temp"
            type="monotone"
            dataKey="temp_min"
            stroke="#2563EB"
            name="Min C"
            dot={false}
            strokeWidth={2}
          />
          <Bar yAxisId="rain" dataKey="rainfall_mm" fill="#2D6A4F" name="Rainfall mm" opacity={0.7} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
