export function riskColor(score: number): string {
  if (score >= 70) return "#DC2626";
  if (score >= 40) return "#D97706";
  return "#16A34A";
}

export function riskLabel(score: number): string {
  if (score >= 70) return "High";
  if (score >= 40) return "Moderate";
  return "Low";
}

export function formatDate(dateStr: string): string {
  if (!dateStr) return "";
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr.slice(5, 10);
  return d.toLocaleDateString("en-KE", { month: "short", day: "numeric" });
}

export function priceSignalColor(signal: number): string {
  if (signal > 0.2) return "#DC2626";
  if (signal < -0.2) return "#16A34A";
  return "#6B7280";
}

export function yieldImpactColor(pct: number): string {
  if (pct > -5) return "#16A34A";
  if (pct > -20) return "#D97706";
  return "#DC2626";
}

export function cn(...classes: (string | false | undefined)[]): string {
  return classes.filter(Boolean).join(" ");
}
