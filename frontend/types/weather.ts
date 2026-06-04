export interface CurrentWeather {
  county: string;
  lat: number;
  lon: number;
  temp: number;
  humidity: number;
  wind: number;
  condition: string;
  rainfall_today: number;
  uv_index: number;
  ai_summary: string;
}

export interface ForecastDay {
  date: string;
  temp_max: number;
  temp_min: number;
  rainfall_mm: number;
  wind_kmh: number;
  condition: string;
}

export interface DashboardWeather extends CurrentWeather {
  forecast: ForecastDay[];
}

export interface County {
  name: string;
  lat: number;
  lon: number;
}
