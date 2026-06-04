"use client";

import { useEffect, useState } from "react";

interface CanopyRingProps {
  pct: number;
  size?: number;
}

export function CanopyRing({ pct, size = 180 }: CanopyRingProps) {
  const [offset, setOffset] = useState(0);
  const stroke = 12;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const target = circumference - (pct / 100) * circumference;

  useEffect(() => {
    const t = setTimeout(() => setOffset(target), 100);
    return () => clearTimeout(t);
  }, [target]);

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#E5E7EB"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#2D6A4F"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 1s ease-out" }}
        />
      </svg>
      <div className="absolute text-center">
        <p className="text-3xl font-bold text-primary">{pct.toFixed(1)}%</p>
        <p className="text-xs text-gray-500">Canopy Coverage</p>
      </div>
    </div>
  );
}
