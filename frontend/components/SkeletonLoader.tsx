"use client";

export function SkeletonLoader({ className = "h-4 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded bg-gray-200 ${className}`} />;
}

export function SkeletonCard() {
  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <SkeletonLoader className="mb-4 h-6 w-1/3" />
      <SkeletonLoader className="mb-2 h-4 w-full" />
      <SkeletonLoader className="h-4 w-2/3" />
    </div>
  );
}

export function SkeletonChart() {
  return (
    <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
      <SkeletonLoader className="mb-4 h-6 w-1/4" />
      <SkeletonLoader className="h-64 w-full" />
    </div>
  );
}
