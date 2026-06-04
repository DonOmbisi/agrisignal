export const CROPS = [
  "Tea",
  "Coffee",
  "Cut Flowers",
  "Avocado",
  "French Beans",
  "Macadamia",
] as const;

export const CROP_WEIGHTS: Record<
  string,
  { drought: number; temp: number; wind: number; flood: number }
> = {
  Tea: { drought: 0.35, temp: 0.40, wind: 0.15, flood: 0.10 },
  Coffee: { drought: 0.30, temp: 0.40, wind: 0.10, flood: 0.20 },
  "Cut Flowers": { drought: 0.25, temp: 0.45, wind: 0.20, flood: 0.10 },
  Avocado: { drought: 0.35, temp: 0.30, wind: 0.15, flood: 0.20 },
  "French Beans": { drought: 0.30, temp: 0.35, wind: 0.15, flood: 0.20 },
  Macadamia: { drought: 0.35, temp: 0.30, wind: 0.20, flood: 0.15 },
};
