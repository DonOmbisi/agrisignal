"use client";

import type { CurrentWeather } from "@/types/weather";

interface WeatherCardProps {
  weather: CurrentWeather;
}

export function WeatherCard({ weather }: WeatherCardProps) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
      <Stat label="Temperature" value={`${weather.temp.toFixed(1)} C`} />
      <Stat label="Humidity" value={`${weather.humidity.toFixed(0)}%`} />
      <Stat label="Wind" value={`${weather.wind.toFixed(0)} km/h`} />
      <Stat label="UV Index" value={weather.uv_index.toFixed(1)} />
      <Stat label="Condition" value={weather.condition} />
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-background p-4 text-center">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 text-lg font-semibold text-primary">{value}</p>
    </div>
  );
}
