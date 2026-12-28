export interface RegionalSummaryRow {
  region_key: string;
  project_count: number;
  total_contract_cost_php: number;
  avg_contract_cost_php: number;
  avg_budget_variance_pct: number;
  avg_schedule_variance_days: number | null;
  psgc_mismatch_count: number;
  psgc_mismatch_pct: number;
  missing_municipality_count: number;
  national_spend_share_pct: number;
  spend_rank: number;
}

export interface ContractorRow {
  contractor_clean: string;
  is_joint_venture: boolean;
  project_count: number;
  total_contract_cost_php: number;
  spend_share_pct: number;
  cumulative_spend_pct: number;
  national_hhi: number;
}

export interface RainfallSpendRow {
  region_key: string;
  infra_year: number;
  project_count: number;
  total_contract_cost_php: number;
  annual_precipitation_mm: number;
  heavy_rain_days: number;
}

export interface ProvenanceSource {
  url: string;
  license: string;
  sha256: string;
  bytes: number;
  records: number;
  date_range?: string;
}

export interface SummaryData {
  exported_at_utc: string;
  totals: {
    project_count: number;
    total_contract_cost_php: number;
    psgc_mismatch_count: number;
    missing_municipality_count: number;
    cost_exceeds_abc_count: number;
    min_year: number | null;
    max_year: number | null;
    national_hhi: number;
  };
  regional_summary: RegionalSummaryRow[];
  top_contractors: ContractorRow[];
  rainfall_vs_spend: RainfallSpendRow[];
  provenance: {
    fetched_at_utc: string;
    sources: Record<string, ProvenanceSource>;
  } | null;
}

export interface ProjectRecord {
  global_id: string;
  contract_id: string;
  infra_year: number | null;
  region_key: string;
  province_reported: string;
  psgc_expected_region_key: string | null;
  municipality_clean: string;
  project_description: string;
  type_of_work: string;
  contractor_clean: string;
  abc_php: number;
  contract_cost_php: number;
  budget_variance_pct: number;
  has_psgc_region_mismatch: boolean;
  has_missing_municipality: boolean;
}

export interface RawProjectsPayload {
  columns: string[];
  rows: unknown[][];
}

export interface DqRunRow {
  batch_id: string;
  evaluated_at: string;
  bronze_rows: number;
  silver_rows: number;
  quarantined_rows: number;
  quarantine_rate_pct: number;
  psgc_mismatch_count: number;
  psgc_mismatch_pct: number;
  missing_municipality_count: number;
  cost_exceeds_abc_count: number;
  cost_exceeds_abc_pct: number;
  sla_status: string;
  sla_messages_json: string;
}

export interface DqData {
  runs: DqRunRow[];
  rule_counts: { rule_name: string; severity: string; count: number }[];
  quarantine_sample: {
    batch_id: string;
    global_id: string;
    contract_id: string;
    rule_name: string;
    reason: string;
  }[];
}

export interface EvalReport {
  evaluated_at_utc: string;
  eval_dataset: string;
  provider: string;
  total_samples: number;
  accuracy: number;
  macro_f1: number;
  weighted_f1: number;
  expected_calibration_error: number;
  escalation_count: number;
  escalation_rate_pct: number;
  escalation_triggers: Record<string, number>;
  per_class: Record<
    string,
    { precision: number; recall: number; f1: number; support: number }
  >;
  confusion_matrix: {
    labels: string[];
    matrix: number[][];
  };
  calibration_bins: {
    range: string;
    count: number;
    avg_confidence: number;
    empirical_accuracy: number;
  }[];
  error_count: number;
  error_samples: {
    global_id: string;
    contract_id: string;
    gold_label: string;
    predicted_class: string;
    confidence: number;
    project_description: string;
    rationale: string;
  }[];
}

export interface LineageManifest {
  schema_version: string;
  generated_at_utc: string;
  models: Record<
    string,
    {
      layer: string;
      grain: string;
      columns: Record<string, { upstream: string[]; transformation: string }>;
    }
  >;
}

export interface TriageOutput {
  predicted_class: string;
  confidence: number;
  provider: string;
  rationale: string;
  matched_signals: string[];
  needs_human_review: boolean;
  escalation_reasons: string[];
  review_id?: string | null;
}

export type ActiveTab = 'overview' | 'projects' | 'dq' | 'ai';
