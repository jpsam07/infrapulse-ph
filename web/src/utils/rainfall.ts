import type { RainfallSpendRow } from '../types';

export interface HubRainfall {
  region: string;
  averageMm: number;
  spendPhp: number;
}

/** Average rain and total spend for each weather hub, wettest first. */
export function rainfallByHub(rows: RainfallSpendRow[]): HubRainfall[] {
  return [...new Set(rows.map((r) => r.region_key))]
    .map((region) => {
      const years = rows.filter((r) => r.region_key === region);
      return {
        region,
        averageMm: years.reduce((sum, r) => sum + r.annual_precipitation_mm, 0) / years.length,
        spendPhp: years.reduce((sum, r) => sum + r.total_contract_cost_php, 0),
      };
    })
    .sort((a, b) => b.averageMm - a.averageMm);
}
