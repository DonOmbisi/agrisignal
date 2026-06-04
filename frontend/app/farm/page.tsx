"use client";

import { useState } from "react";

import { SkeletonCard } from "@/components/SkeletonLoader";
import { TreeResults } from "@/components/TreeResults";
import { TreeUploader } from "@/components/TreeUploader";
import type { TreeAnalysisResult } from "@/types/trees";

export default function FarmPage() {
  const [result, setResult] = useState<TreeAnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-primary">Farm Intelligence</h1>
        <p className="text-sm text-gray-500">
          AI-powered canopy analysis via WeatherAI tree detection
        </p>
      </div>

      <TreeUploader onResult={setResult} onLoading={setLoading} />

      {loading && (
        <div className="mt-8 space-y-4">
          <p className="text-sm text-gray-500">Analyzing canopy - this may take 4-8 seconds...</p>
          <SkeletonCard />
          <SkeletonCard />
        </div>
      )}

      {result && !loading && (
        <div className="mt-8">
          <TreeResults result={result} />
        </div>
      )}

      {!result && !loading && (
        <div className="mt-12 text-center text-gray-400">
          <p className="text-4xl">TREE</p>
          <p className="mt-2 text-sm">Upload a farm image to begin canopy analysis</p>
        </div>
      )}
    </div>
  );
}
