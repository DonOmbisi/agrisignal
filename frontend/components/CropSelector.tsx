"use client";

import { CROPS } from "@/lib/crops";

interface CropSelectorProps {
  value: string;
  onChange: (crop: string) => void;
}

export function CropSelector({ value, onChange }: CropSelectorProps) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="rounded-lg border border-border bg-white px-4 py-2 text-sm font-medium text-text focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
    >
      {CROPS.map((c) => (
        <option key={c} value={c}>
          {c}
        </option>
      ))}
    </select>
  );
}
