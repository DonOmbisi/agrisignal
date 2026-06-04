"use client";

import type { RiskCurrent } from "@/types/risk";
import { priceSignalColor } from "@/lib/utils";

interface PriceSignalCardProps {
  current: RiskCurrent;
}

export function PriceSignalCard({ current }: PriceSignalCardProps) {
  const color = priceSignalColor(current.price_signal);
  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">Price Pressure Signal</p>
          <p className="mt-1 text-3xl font-bold" style={{ color }}>
            {current.price_signal >= 0 ? "+" : ""}
            {current.price_signal.toFixed(2)}
          </p>
          <p className="mt-2 text-sm text-gray-600">{current.price_signal_label}</p>
        </div>
        <span
          className="rounded-full px-3 py-1 text-xs font-semibold text-white"
          style={{ backgroundColor: color }}
        >
          {(current.confidence * 100).toFixed(0)}% conf.
        </span>
      </div>
    </div>
  );
}
