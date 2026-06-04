export interface TreeHealth {
  healthy: number;
  needs_care: number;
  needs_replacement: number;
}

export interface TreeAnalysisResult {
  analysis_id: string;
  timestamp?: string;
  farmer_id?: string;
  county?: string;
  land_acres?: number;
  total_tree_count: number;
  tree_density_per_acre?: number;
  confidence_score: number;
  canopy_coverage_pct: number;
  tree_health: TreeHealth;
  observations: string[];
  recommendations: string[];
  original_image_url?: string;
  overlay_image_url?: string;
  yield_impact_pct: number;
}

export interface TreeHistoryItem extends TreeAnalysisResult {
  id?: number;
  created_at?: string;
  crop_type?: string;
}
