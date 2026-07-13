import type { DashboardWeather } from "./weather";

export interface ValidationMetrics {
  directional_hit_rate?: number;
  out_of_sample_r2?: number;
  mae?: number;
  n_folds?: number;
  is_reliable?: boolean;
  used_pooled_model?: boolean;
}

export interface RiskCurrent {
  supply_risk: number;
  logistics_risk: number;
  price_signal: number;
  price_signal_label: string;
  confidence: number;
  drought_zscore: number;
  temp_zscore: number;
  wind_zscore: number;
  validation_metrics?: ValidationMetrics;
}

export interface RiskTrendDay {
  date: string;
  supply_risk: number;
  logistics_risk: number;
  price_signal_proxy: number;
  drought_zscore?: number;
  temp_zscore?: number;
  wind_zscore?: number;
}

export interface RiskResponse {
  county: string;
  crop: string;
  computed_at: string;
  current: RiskCurrent;
  trend: RiskTrendDay[];
  analyst_note: string;
  price_data_source?: string;
}

export interface RiskHistoryDay {
  date: string;
  supply_risk: number;
  logistics_risk: number;
  price_signal: number;
}


export interface CropRiskSummary {
  crop: string;
  supply_risk: number;
  logistics_risk: number;
  price_signal: number;
  price_signal_label: string;
  confidence: number;
}

export interface DashboardResponse {
  weather: DashboardWeather;
  crop_risks: CropRiskSummary[];
}
