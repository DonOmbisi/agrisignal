"use client";

import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { TreeHealth } from "@/types/trees";

interface HealthPieChartProps {
  health: TreeHealth;
}

const COLORS = ["#16A34A", "#D97706", "#DC2626"];

export function HealthPieChart({ health }: HealthPieChartProps) {
  const data = [
    { name: "Healthy", value: health.healthy },
    { name: "Needs Care", value: health.needs_care },
    { name: "Needs Replacement", value: health.needs_replacement },
  ].filter((d) => d.value > 0);

  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <h3 className="mb-4 text-lg font-semibold text-primary">Tree Health Breakdown</h3>
      <ResponsiveContainer width="100%" height={240}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={50}
            outerRadius={90}
            paddingAngle={2}
            dataKey="value"
            label={({ name, value }) => `${name}: ${value}`}
          >
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
