"use client";

import type { RiskCurrent } from "@/types/risk";
import { priceSignalColor, riskColor, riskLabel } from "@/lib/utils";

interface RiskGaugesProps {
  current: RiskCurrent;
  priceDataSource?: string;
}

function ConfidenceBadge({ 
  confidence, 
  validationMetrics 
}: { 
  confidence: number; 
  validationMetrics?: RiskCurrent["validation_metrics"];
}) {
  const isReliable = validationMetrics?.is_reliable;
  const hitRate = validationMetrics?.directional_hit_rate;
  const nFolds = validationMetrics?.n_folds;
  const usedPooled = validationMetrics?.used_pooled_model;

  if (!isReliable) {
    return (
      <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-700 border border-amber-200">
        <span className="flex h-2 w-2 rounded-full bg-amber-500" />
        <span>Low confidence: insufficient history ({nFolds || 0} samples)</span>
      </div>
    );
  }

  return (
    <div className="mt-3 space-y-2">
      <div className="inline-flex items-center gap-2 rounded-full bg-green-50 px-3 py-1.5 text-xs font-medium text-green-700 border border-green-200">
        <span className="flex h-2 w-2 rounded-full bg-green-500" />
        <span>Directional accuracy: {((hitRate || 0) * 100).toFixed(0)}%</span>
      </div>
      {usedPooled && (
        <p className="text-xs text-gray-500">Using pooled regional model</p>
      )}
    </div>
  );
}

function GaugeBar({ value, color }: { value: number; color: string }) {
  return (
    <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
      <div
        className="h-full rounded-full transition-all duration-500"
        style={{ width: `${Math.min(100, Math.max(0, value))}%`, backgroundColor: color }}
      />
    </div>
  );
}

function ZBar({ label, z }: { label: string; z: number }) {
  const pct = ((Math.min(3, Math.max(-3, z)) + 3) / 6) * 100;
  return (
    <div className="flex items-center gap-2 text-xs">
      <span className="w-14 text-gray-500">{label}</span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-gray-100">
        <div className="h-full rounded-full bg-secondary" style={{ width: `${pct}%` }} />
      </div>
      <span className="w-8 text-right font-mono text-gray-600">{z.toFixed(1)}</span>
    </div>
  );
}

export function RiskGauges({ current, priceDataSource = "synthetic_demo" }: RiskGaugesProps) {
  const sriColor = riskColor(current.supply_risk);
  const lriColor = riskColor(current.logistics_risk);
  const psiColor = priceSignalColor(current.price_signal);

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
    <div className="grid gap-4 md:grid-cols-3">
      <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
        <p className="text-sm font-medium text-gray-500">Supply Risk Index</p>
        <p className="mt-1 text-4xl font-bold" style={{ color: sriColor }}>
          {current.supply_risk.toFixed(1)}
        </p>
        <GaugeBar value={current.supply_risk} color={sriColor} />
        <p className="mt-2 text-sm text-gray-600">{riskLabel(current.supply_risk)} supply stress</p>
        <div className="mt-4 space-y-1.5 border-t border-border pt-3">
          <p className="text-xs font-semibold uppercase text-gray-400">Z-Score Factors</p>
          <ZBar label="Drought" z={current.drought_zscore} />
          <ZBar label="Temp" z={current.temp_zscore} />
          <ZBar label="Wind" z={current.wind_zscore} />
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
        <p className="text-sm font-medium text-gray-500">Logistics Risk Index</p>
        <p className="mt-1 text-4xl font-bold" style={{ color: lriColor }}>
          {current.logistics_risk.toFixed(1)}
        </p>
        <GaugeBar value={current.logistics_risk} color={lriColor} />
        <p className="mt-2 text-sm text-gray-600">
          Transport &amp; handling disruption risk
        </p>
      </div>

      <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
        <p className="text-sm font-medium text-gray-500">Price Pressure Signal</p>
        <p className="mt-1 text-4xl font-bold" style={{ color: psiColor }}>
          {current.price_signal >= 0 ? "+" : ""}
          {current.price_signal.toFixed(2)}
        </p>
        <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-gray-100">
          <div
            className="h-full rounded-full"
            style={{
              width: `${((current.price_signal + 1) / 2) * 100}%`,
              backgroundColor: psiColor,
            }}
          />
        </div>
        <p className="mt-2 text-sm text-gray-600">{current.price_signal_label}</p>
        <ConfidenceBadge 
          confidence={current.confidence} 
          validationMetrics={current.validation_metrics}
        />
        <div className="mt-3 pt-3 border-t border-border">
          {getProvenanceBadge()}
        </div>
      </div>
    </div>
  );
}
