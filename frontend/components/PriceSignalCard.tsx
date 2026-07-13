"use client";

import type { RiskCurrent } from "@/types/risk";
import { priceSignalColor } from "@/lib/utils";

interface PriceSignalCardProps {
  current: RiskCurrent;
  priceDataSource?: string;
}

export function PriceSignalCard({ current, priceDataSource = "synthetic_demo" }: PriceSignalCardProps) {
  const color = priceSignalColor(current.price_signal);
  const isReliable = current.validation_metrics?.is_reliable;
  const hitRate = current.validation_metrics?.directional_hit_rate;
  const nFolds = current.validation_metrics?.n_folds;

  // Provenance badge styling
  const getProvenanceBadge = () => {
    if (priceDataSource === "world_bank_pink_sheet") {
      return (
        <span className="inline-flex items-center rounded-full bg-green-50 px-2 py-1 text-xs font-medium text-green-700 border border-green-200">
          <span className="w-1.5 h-1.5 rounded-full bg-green-500 mr-1.5"></span>
          Real market data (World Bank)
        </span>
      );
    } else if (priceDataSource === "kenyan_domestic") {
      return (
        <span className="inline-flex items-center rounded-full bg-blue-50 px-2 py-1 text-xs font-medium text-blue-700 border border-blue-200">
          <span className="w-1.5 h-1.5 rounded-full bg-blue-500 mr-1.5"></span>
          Kenyan domestic data
        </span>
      );
    } else {
      return (
        <span className="inline-flex items-center rounded-full bg-gray-50 px-2 py-1 text-xs font-medium text-gray-600 border border-gray-200 border-dashed">
          <span className="w-1.5 h-1.5 rounded-full bg-gray-400 mr-1.5"></span>
          Demo data — pending real price feed
        </span>
      );
    }
  };

  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-500">Price Pressure Signal</p>
          <p className="mt-1 text-3xl font-bold" style={{ color }}>
            {current.price_signal >= 0 ? "+" : ""}
            {current.price_signal.toFixed(2)}
          </p>
          <p className="mt-2 text-sm text-gray-600">{current.price_signal_label}</p>
        </div>
        <div className="text-right">
          {isReliable ? (
            <span
              className="rounded-full px-3 py-1 text-xs font-semibold text-white"
              style={{ backgroundColor: color }}
            >
              {((hitRate || 0) * 100).toFixed(0)}% accuracy
            </span>
          ) : (
            <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-700 border border-amber-200">
              Low confidence ({nFolds || 0} samples)
            </span>
          )}
        </div>
      </div>
      <div className="pt-3 border-t border-border">
        {getProvenanceBadge()}
      </div>
    </div>
  );
}
