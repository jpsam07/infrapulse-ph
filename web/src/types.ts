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
  source_last_edited: string | null;
  semantic_source?: string;
  totals: {
    project_count: number;
    contract_count: number;
    completion_window_start: string | null;
    completion_window_end: string | null;
    total_contract_cost_php: number;
    psgc_mismatch_count: number;
    missing_municipality_count: number;
    cost_exceeds_abc_count: number;
    material_over_abc_count: number;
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

export interface RefreshRecord {
  last_checked_at_utc: string;
  last_published_at_utc: string;
}

/** Contracts from the DPWH status source. Never add its totals to the ledger's (ADR-0020). */
export interface UnfinishedData {
  source: { repository: string; revision: string; license: string };
  reference_date: string;
  summary: {
    status: string;
    region_key: string;
    contract_count: number;
    contract_cost_php: number | null;
    unknown_cost_count: number;
    past_original_due_date_count: number;
    past_due_and_unfinished_count: number;
    past_due_and_unfinished_cost_php: number | null;
    reported_complete_count: number;
  }[];
  columns: string[];
  rows: (string | number | boolean | null)[][];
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

export interface BlindEvalReport {
  label_provenance: string;
  sample_size: number;
  tier_0_heuristic_rules: { accuracy: number; accuracy_ci_95: [number, number] };
  tier_1_supervised_nlp_ml: { accuracy: number; accuracy_ci_95: [number, number] };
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
  three_tier_ladder?: {
    tier_0_heuristic_rules: {
      label: string;
      total_samples: number;
      accuracy: number;
      macro_f1: number;
      weighted_f1: number;
      expected_calibration_error: number;
    };
    tier_1_supervised_nlp_ml: {
      label: string;
      cv_folds: number;
      zero_train_test_overlap_verified: boolean;
      out_of_fold_metrics: {
        total_samples: number;
        accuracy: number;
        macro_f1: number;
        weighted_f1: number;
        expected_calibration_error: number;
      };
      holdout_split: {
        train_size: number;
        test_size: number;
        disjoint_contract_ids: boolean;
        accuracy: number;
        macro_f1: number;
        weighted_f1: number;
        expected_calibration_error: number;
      };
      top_predictive_terms: Record<string, string[]>;
    };
    tier_2_llm_escalation: {
      label: string;
      routing_rule: string;
      escalated_from_tier1_count: number;
      escalated_from_tier1_pct: number;
      prompt_injection_guard: string;
    };
  };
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

export interface MissingColumnStat {
  column: string;
  missing_count: number;
  missing_pct: number;
}

export interface DateColumnFormatStat {
  column: string;
  us_mm_dd_yyyy: number;
  unix_epoch_ms: number;
  iso_yyyy_mm_dd: number;
  blank_null: number;
  other: number;
}

export interface HistogramBucket {
  label: string;
  count: number;
  pct: number;
  spend_php_b: number | null;
}

export interface InventoryAudit {
  bronze_total_rows: number;
  bronze_batch_count: number;
  latest_batch_id: string | null;
  latest_batch_rows: number;
  silver_rows: number;
  unique_contract_ids: number;
  quarantine_rows: number;
  dq_findings_rows: number;
  unique_contractors: number;
  min_year: number | null;
  max_year: number | null;
  bronze_missing_columns: MissingColumnStat[];
  date_format_mix: DateColumnFormatStat[];
}

export interface CostDistribution {
  count: number;
  total_spend_php_b: number;
  min_php_m: number;
  q25_php_m: number;
  median_php_m: number;
  mean_php_m: number;
  sd_php_m: number;
  q75_php_m: number;
  p90_php_m: number;
  p95_php_m: number;
  max_php_m: number;
  iqr_php_m: number;
  mad_php_m: number;
  trimmed_mean_5pct_php_m: number;
  buckets: HistogramBucket[];
}

export interface ExtremeContractSample {
  contract_id: string;
  region_key: string;
  province: string;
  abc_php_m: number;
  contract_cost_php_m: number;
  budget_variance_pct: number;
  schedule_variance_days: number | null;
  description: string;
}

export interface BudgetVarianceAudit {
  count: number;
  min_pct: number;
  median_pct: number;
  mean_pct: number;
  max_pct: number;
  exact_equal_abc_count: number;
  over_abc_total_count: number;
  over_abc_rounding_only_count: number;
  over_abc_pct: number;
  multi_component_contract_ids: number;
  buckets: HistogramBucket[];
  lowest_examples: ExtremeContractSample[];
  highest_examples: ExtremeContractSample[];
}

export interface ScheduleVarianceAudit {
  dated_count: number;
  missing_target_date_count: number;
  early_count: number;
  on_time_count: number;
  late_count: number;
  late_pct: number;
  one_day_after_count: number;
  over_30d_count: number;
  over_30d_pct: number;
  due_before_window_count: number;
  due_before_window_over_30d_count: number;
  due_in_window_over_30d_pct: number;
  min_days: number | null;
  q25_days: number | null;
  median_days: number | null;
  mean_days: number | null;
  q75_days: number | null;
  max_days: number | null;
  buckets: HistogramBucket[];
  most_delayed_examples: ExtremeContractSample[];
}

export interface YearCoverageRow {
  infra_year: number;
  project_count: number;
  spend_php_b: number;
  share_of_projects_pct: number;
  is_partial_coverage: boolean;
}

export interface CoverageAudit {
  completion_window_start: string | null;
  completion_window_end: string | null;
  by_year: YearCoverageRow[];
  same_funding_and_infra_year_count: number;
  different_funding_year_count: number;
}

export interface DuplicateCoordinateCluster {
  latitude: number;
  longitude: number;
  project_count: number;
  sample_province: string;
}

export interface CoordinateAudit {
  total_rows: number;
  in_ph_bounding_box_count: number;
  outside_ph_bounding_box_count: number;
  missing_coord_count: number;
  min_lat: number | null;
  max_lat: number | null;
  min_lon: number | null;
  max_lon: number | null;
  top_shared_points: DuplicateCoordinateCluster[];
}

export interface JointVentureRow {
  group: string;
  is_joint_venture: boolean;
  project_count: number;
  spend_php_b: number;
  spend_share_pct: number;
  median_cost_php_m: number;
  mean_cost_php_m: number;
  over_abc_pct: number;
}

export interface LocalHhiRow {
  province: string;
  region_key: string;
  project_count: number;
  spend_php_b: number;
  unique_contractors: number;
  local_hhi: number;
  top_contractor_share_pct: number;
  concentration_tier: string;
}

export interface PsgcMismatchPattern {
  reported_region: string;
  expected_psgc_region: string;
  count: number;
}

export interface TriageClassBreakdown {
  predicted_class: string;
  project_count: number;
  project_share_pct: number;
  spend_php_b: number;
}

export interface TriageTriggerBreakdown {
  trigger: string;
  count: number;
  pct: number;
}

export interface FullLedgerTriageAudit {
  total_projects: number;
  generic_type_of_work_count: number;
  generic_type_of_work_pct: number;
  escalated_count: number;
  escalated_pct: number;
  auto_approved_count: number;
  auto_approved_pct: number;
  classes: TriageClassBreakdown[];
  triggers: TriageTriggerBreakdown[];
}

export interface FanoutProof {
  region_key: string;
  infra_year: number;
  true_rows: number;
  true_spend_php_b: number;
  naive_joined_rows: number;
  naive_spend_php_b: number;
  inflation_multiplier: number;
}

export interface TraceContractReceipt {
  contract_id: string;
  role_label: string;
  region_reported: string;
  region_key: string;
  province_reported: string;
  psgc_expected_region_key: string | null;
  has_psgc_region_mismatch: boolean;
  municipality_clean: string | null;
  abc_php: number;
  contract_cost_php: number;
  budget_variance_pct: number;
  start_date_raw: string | null;
  completion_date_original_raw: string | null;
  completion_date_actual_raw: string | null;
  start_date_iso: string | null;
  completion_date_original_iso: string | null;
  completion_date_actual_iso: string | null;
  schedule_variance_days: number | null;
  type_of_work: string;
  project_description: string;
  triage_class: string;
  triage_confidence: number;
  needs_human_review: boolean;
  escalation_reasons: string[];
}

export interface EdaReport {
  generated_at_utc: string;
  inventory: InventoryAudit;
  cost_distribution: CostDistribution;
  budget_variance: BudgetVarianceAudit;
  schedule_variance: ScheduleVarianceAudit;
  coverage: CoverageAudit;
  coordinates: CoordinateAudit;
  joint_ventures: JointVentureRow[];
  national_hhi: number;
  local_hhi_min_projects: number;
  local_hhi_top_provinces: LocalHhiRow[];
  psgc_mismatch_patterns: PsgcMismatchPattern[];
  full_ledger_triage: FullLedgerTriageAudit;
  fanout_proof: FanoutProof | null;
  trace_contracts: TraceContractReceipt[];
  caveats: string[];
}

export type AnomalyFilter = 'all' | 'psgc' | 'over_abc' | 'high_value';

export interface ProjectDeepLinkFilter {
  anomaly?: AnomalyFilter;
  region?: string;
  province?: string;
  contractId?: string;
  nonce?: number;
}

export interface HybridSearchHit {
  contract_id: string;
  region_key: string;
  province_reported: string;
  municipality_clean: string;
  project_description: string;
  type_of_work: string;
  contractor_clean: string;
  infra_year: number | null;
  contract_cost_php: number;
  rrf_score: number;
  bm25_score: number;
  bm25_rank: number | null;
  dense_score: number;
  dense_rank: number | null;
}

export interface SearchEvalBundle {
  exported_at_utc: string;
  ir_eval: {
    provider: string;
    corpus_source?: string;
    corpus_size: number;
    query_count: number;
    rrf_k: number;
    recall_at_5: number;
    mrr: number;
    ndcg_at_5: number;
    comparison?: Record<
      'bm25_only' | 'dense_only' | 'hybrid_rrf',
      { recall_at_5: number; mrr: number; ndcg_at_5: number }
    >;
    sample_queries: {
      query_id: string;
      query_type: string;
      query: string;
      recall_at_5: number;
      mrr: number;
      ndcg_at_5: number;
    }[];
  };
  governance: {
    odcs_contract: string;
    monetary_precision: string;
    lakehouse_formats: string[];
    openlineage_spec: string;
    api_access: string;
    oltp_vector_store: string;
    ml_tracking: string;
  };
}

export interface MlRiskReport {
  evaluated_at_utc: string;
  target_definition: string;
  feature_source: string;
  split_strategy: string;
  train_years: number[];
  test_years: number[];
  train_size: number;
  test_size: number;
  train_positive_rate: number;
  test_positive_rate: number;
  feature_columns: string[];
  heuristic_baseline: {
    model_name: string;
    pr_auc: number;
    roc_auc: number;
    brier_score: number;
    expected_calibration_error: number;
  };
  classical_ml: {
    model_name: string;
    pr_auc: number;
    roc_auc: number;
    brier_score: number;
    expected_calibration_error: number;
  };
  pr_auc_lift: number;
  beats_heuristic_on_pr_auc: boolean;
  subgroup_slices: {
    dimension: string;
    slice_value: string;
    support: number;
    positive_count: number;
    positive_rate: number;
    pr_auc: number | null;
    brier_score: number;
  }[];
  cost_matrix_threshold: {
    tau_star: number;
    flagged_count: number;
    flagged_rate_pct: number;
    precision_at_tau: number;
    recall_at_tau: number;
    expected_net_value_php: number;
  };
  test_positive_count: number;
  confidence_intervals: {
    metric: string;
    point_estimate: number;
    ci_low: number;
    ci_high: number;
  }[];
  top_risk_explanations: {
    contract_id: string;
    region_key: string;
    infra_year: number;
    contract_cost_php_m: number;
    predicted_delay_prob: number;
    base_value: number;
    actual_severely_delayed: boolean;
    attribution_sum_error: number;
    top_drivers: { feature: string; value: unknown; contribution: number }[];
  }[];
  drift_report: {
    feature: string;
    psi: number;
    psi_status: string;
    ks_statistic: number;
    ks_p_value: number;
    reference_mean: number;
    scoring_mean: number;
  }[];
  mlflow_run_id: string;
  mlflow_mode: string;
}

export interface InferentialStatsReport {
  computed_at_utc: string;
  semantic_source: string;
  seed: number;
  total_projects: number;
  cost_mix_rate_by_jv: {
    metric_name: string;
    period_t0_label: string;
    period_t1_label: string;
    aggregate_t0: number;
    aggregate_t1: number;
    total_delta: number;
    rate_effect: number;
    mix_effect: number;
    interaction_effect: number;
    simpson_reversal_detected: boolean;
  } | null;
  bootstrap_cis: {
    metric_name: string;
    n: number;
    point_estimate: number;
    ci_low: number;
    ci_high: number;
  }[];
  causal_framing: {
    problem_class: string;
    causal_claim_allowed: boolean;
    guidance: string;
  };
}

export type ActiveTab = 'story' | 'overview' | 'projects' | 'unfinished' | 'dq' | 'ai';
