"use client";

import { useState } from "react";

import type { TreeAnalysisResult } from "@/types/trees";
import { yieldImpactColor } from "@/lib/utils";
import { CanopyRing } from "./CanopyRing";
import { HealthPieChart } from "./HealthPieChart";

interface TreeResultsProps {
  result: TreeAnalysisResult;
}

export function TreeResults({ result }: TreeResultsProps) {
  const [showOverlay, setShowOverlay] = useState(false);

  const impactColor = yieldImpactColor(result.yield_impact_pct);
  const health = result.tree_health || { healthy: 0, needs_care: 0, needs_replacement: 0 };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard label="Total Trees" value={String(result.total_tree_count)} />
        <StatCard
          label="Density / Acre"
          value={result.tree_density_per_acre?.toFixed(1) ?? "-"}
        />
        <StatCard
          label="Confidence"
          value={`${((result.confidence_score || 0) * 100).toFixed(0)}%`}
        />
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <div className="flex flex-col items-center justify-center rounded-xl border border-border bg-card p-6 shadow-sm">
          <CanopyRing pct={result.canopy_coverage_pct || 0} />
        </div>
        <HealthPieChart health={health} />
      </div>

      {(result.original_image_url || result.overlay_image_url) && (
        <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-primary">Image Analysis</h3>
            <div className="flex gap-2 md:hidden">
              <button
                onClick={() => setShowOverlay(false)}
                className={`rounded-lg px-3 py-1 text-sm ${!showOverlay ? "bg-primary text-white" : "bg-gray-100"}`}
              >
                Original
              </button>
              <button
                onClick={() => setShowOverlay(true)}
                className={`rounded-lg px-3 py-1 text-sm ${showOverlay ? "bg-primary text-white" : "bg-gray-100"}`}
              >
                Overlay
              </button>
            </div>
          </div>
          <div className="hidden gap-4 md:grid md:grid-cols-2">
            {result.original_image_url && (
              <div>
                <p className="mb-2 text-sm text-gray-500">Original</p>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={result.original_image_url} alt="Original farm" className="rounded-lg" />
              </div>
            )}
            {result.overlay_image_url && (
              <div>
                <p className="mb-2 text-sm text-gray-500">Annotated Overlay</p>
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={result.overlay_image_url} alt="Overlay analysis" className="rounded-lg" />
              </div>
            )}
          </div>
          <div className="md:hidden">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={showOverlay ? result.overlay_image_url : result.original_image_url}
              alt="Farm analysis"
              className="w-full rounded-lg"
            />
          </div>
        </div>
      )}

      {result.observations?.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
          <h3 className="mb-3 text-lg font-semibold text-primary">Observations</h3>
          <ul className="space-y-2">
            {result.observations.map((obs, i) => (
              <li key={i} className="text-sm text-gray-700">
                - {obs}
              </li>
            ))}
          </ul>
        </div>
      )}

      {result.recommendations?.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
          <h3 className="mb-3 text-lg font-semibold text-primary">Recommendations</h3>
          <ul className="space-y-2">
            {result.recommendations.map((rec, i) => (
              <li key={i} className="text-sm text-gray-700">
                - {rec}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div
        className="rounded-xl border-2 p-6 shadow-sm"
        style={{ borderColor: impactColor, backgroundColor: `${impactColor}10` }}
      >
        <p className="text-sm font-medium text-gray-500">Estimated Yield Impact vs Optimal</p>
        <p className="mt-1 text-4xl font-bold" style={{ color: impactColor }}>
          {result.yield_impact_pct > 0 ? "+" : ""}
          {result.yield_impact_pct.toFixed(1)}%
        </p>
        <p className="mt-2 text-sm text-gray-600">
          Based on {health.needs_care} trees needing care (15% yield drag each) and{" "}
          {health.needs_replacement} needing replacement (40% yield drag each).
        </p>
      </div>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-border bg-card p-4 text-center shadow-sm">
      <p className="text-xs font-medium uppercase text-gray-500">{label}</p>
      <p className="mt-1 text-2xl font-bold text-primary">{value}</p>
    </div>
  );
}
