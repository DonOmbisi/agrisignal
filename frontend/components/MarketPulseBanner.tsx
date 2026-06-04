"use client";

import type { CropRiskSummary } from "@/types/risk";
import { riskColor } from "@/lib/utils";

interface MarketPulseBannerProps {
  alerts: CropRiskSummary[];
}

export function MarketPulseBanner({ alerts }: MarketPulseBannerProps) {
  const top3 = [...alerts].sort((a, b) => b.supply_risk - a.supply_risk).slice(0, 3);

  if (top3.length === 0) return null;

  return (
    <div className="flex flex-col gap-2 sm:flex-row sm:gap-4">
      {top3.map((alert) => (
        <div
          key={alert.crop}
          className="flex flex-1 items-center gap-3 rounded-lg border border-border bg-white px-4 py-3 shadow-sm"
          style={{ borderLeftWidth: 4, borderLeftColor: riskColor(alert.supply_risk) }}
        >
          <div className="flex-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
              {alert.crop}
            </p>
            <p className="text-sm font-medium text-text">
              SRI {alert.supply_risk.toFixed(0)} - {alert.price_signal_label.split("-")[0].trim()}
            </p>
          </div>
          <span
            className="rounded-full px-2 py-0.5 text-xs font-bold text-white"
            style={{ backgroundColor: riskColor(alert.supply_risk) }}
          >
            {alert.supply_risk >= 70 ? "ALERT" : alert.supply_risk >= 40 ? "WATCH" : "OK"}
          </span>
        </div>
      ))}
    </div>
  );
}
