import { useMemo, useState } from 'react';
import type * as echarts from 'echarts';
import { CurrencyInput } from '../components/CurrencyInput';
import { EChartBox } from '../components/EChartBox';
import { TermExplainer } from '../components/TermExplainer';
import type { ChartPalette } from '../hooks/useTheme';
import type {
  BlindEvalReport,
  EvalReport,
  HybridSearchHit,
  MlRiskReport,
  ProjectRecord,
  SearchEvalBundle,
  TriageOutput,
} from '../types';
import { formatClassLabel, formatPhpCompact, runOfflineTriageClient } from '../utils/format';
import { runClientSearch } from '../utils/search';

interface AiTriageViewProps {
  evalReport: EvalReport;
  blindEval?: BlindEvalReport | null;
  mlRisk?: MlRiskReport | null;
  projects: ProjectRecord[];
  searchEval: SearchEvalBundle | null;
  liveApiBaseUrl: string;
  chartPalette: ChartPalette;
}

export function AiTriageView({
  evalReport,
  blindEval,
  mlRisk,
  projects,
  searchEval,
  liveApiBaseUrl,
  chartPalette,
}: AiTriageViewProps) {
  const [searchQuery, setSearchQuery] = useState('riverbank slope stabilization Taguig');
  const [searchHits, setSearchHits] = useState<HybridSearchHit[]>(() =>
    runClientSearch('riverbank slope stabilization Taguig', projects, 6)
  );
  const [searchLoading, setSearchLoading] = useState(false);
  const [description, setDescription] = useState(
    'Construction of Flood Mitigation Structure with Desilting along Bulacao River, Cebu City'
  );
  const typeOfWork = 'Construction of Flood Mitigation Structure';
  const [abcPhp, setAbcPhp] = useState(95_000_000);
  const [costPhp, setCostPhp] = useState(102_000_000);
  const [psgcMismatch, setPsgcMismatch] = useState(false);
  const [result, setResult] = useState<TriageOutput | null>(() =>
    runOfflineTriageClient({
      project_description:
        'Construction of Flood Mitigation Structure with Desilting along Bulacao River, Cebu City',
      type_of_work: 'Construction of Flood Mitigation Structure',
      abc_php: 95_000_000,
      contract_cost_php: 102_000_000,
      has_psgc_region_mismatch: false,
    })
  );
  const [submitting, setSubmitting] = useState(false);
  const [apiNotice, setApiNotice] = useState<string | null>(null);

  const confusionOption = useMemo<echarts.EChartsOption>(() => {
    const shortLabels = evalReport.confusion_matrix.labels.map((l) => l.replace('_', '\n'));
    const data: [number, number, number][] = [];
    let maxVal = 1;
    evalReport.confusion_matrix.matrix.forEach((row, rIdx) => {
      row.forEach((val, cIdx) => {
        if (val > maxVal) maxVal = val;
        data.push([cIdx, rIdx, val]);
      });
    });

    return {
      tooltip: {
        position: 'top',
        backgroundColor: chartPalette.surfaceCard,
        borderColor: chartPalette.borderHairline,
        textStyle: {
          color: chartPalette.inkPrimary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 12,
        },
        formatter: (params: unknown) => {
          const p = params as { value: [number, number, number] };
          const [predIdx, goldIdx, count] = p.value;
          return `Label: ${evalReport.confusion_matrix.labels[goldIdx]}<br/>Pred: ${evalReport.confusion_matrix.labels[predIdx]}<br/>Count: ${count}`;
        },
      },
      grid: { left: 118, right: 24, top: 16, bottom: 72 },
      xAxis: {
        type: 'category',
        data: shortLabels,
        axisLabel: { color: chartPalette.inkSecondary, fontSize: 10, interval: 0 },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
      },
      yAxis: {
        type: 'category',
        data: shortLabels,
        inverse: true,
        axisLabel: { color: chartPalette.inkSecondary, fontSize: 10 },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
      },
      visualMap: {
        min: 0,
        max: maxVal,
        show: false,
        inRange: {
          color: [chartPalette.heatmapLow, chartPalette.heatmapMid, chartPalette.heatmapHigh],
        },
      },
      series: [
        {
          name: 'Confusion Matrix',
          type: 'heatmap',
          data,
          label: {
            show: true,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 12,
            color: chartPalette.heatmapLabel,
          },
          itemStyle: { borderColor: chartPalette.surfaceCard, borderWidth: 2 },
        },
      ],
    };
  }, [evalReport, chartPalette]);

  const handleTriage = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setApiNotice(null);
    const payload = {
      project_description: description,
      type_of_work: typeOfWork,
      abc_php: abcPhp,
      contract_cost_php: costPhp,
      has_psgc_region_mismatch: psgcMismatch,
      enqueue_if_needed: true,
    };

    if (liveApiBaseUrl.trim()) {
      try {
        const resp = await fetch(`${liveApiBaseUrl.replace(/\/$/, '')}/api/v1/triage`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = (await resp.json()) as TriageOutput;
        setResult(data);
        setSubmitting(false);
        return;
      } catch {
        setApiNotice('Live FastAPI unreachable; fell back to deterministic offline triage.');
      }
    }

    setResult(runOfflineTriageClient(payload));
    setSubmitting(false);
  };

  const handleHybridSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    setSearchLoading(true);
    if (liveApiBaseUrl.trim()) {
      try {
        const resp = await fetch(
          `${liveApiBaseUrl.replace(/\/$/, '')}/api/v1/search?q=${encodeURIComponent(q)}&limit=6`
        );
        if (resp.ok) {
          const data = (await resp.json()) as { items: HybridSearchHit[] };
          setSearchHits(data.items);
          setSearchLoading(false);
          return;
        }
      } catch {
        // Fall back to client-side BM25 search.
      }
    }
    setSearchHits(runClientSearch(q, projects, 6));
    setSearchLoading(false);
  };

  const recallInterval = mlRisk?.confidence_intervals.find((ci) => ci.metric === 'recall_at_tau');
  const prAucInterval = mlRisk?.confidence_intervals.find((ci) => ci.metric === 'ml_pr_auc');
  const rulesAgreed = evalReport.total_samples - evalReport.error_count;

  return (
    <section aria-labelledby="ai-heading" className="space-y-6">
      <div className="space-y-1">
        <h1
          id="ai-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          ML &amp; AI Lab: Classical tabular risk, 3-tier classification, and full-corpus search
        </h1>
        <p className="text-sm text-ink-secondary">
          Clear engineering separation across three modeling surfaces: (1) point-in-time Classical
          Tabular ML for severe schedule delay risk, (2) a 3-tier work-type classification ladder
          (Heuristic vs Supervised NLP vs LLM escalation), and (3) full-corpus search, where plain BM25 currently wins.
        </p>
      </div>

      {mlRisk && (
        <article className="ledger-card p-5 space-y-4" aria-labelledby="ml-delay-heading">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 id="ml-delay-heading" className="text-sm font-semibold text-ink-primary">
                1. Classical Tabular ML: Severe schedule delay risk (&gt; 90 days late) beats
                heuristic baseline by +{(mlRisk.pr_auc_lift * 100).toFixed(1)} PR-AUC points (a 0 to 100 score for ranking rare cases)
              </h2>
              <p className="text-xs text-ink-secondary mt-0.5">
                Uses only facts known when each contract started. Trained on settled contracts up to 2023 [
                {mlRisk.train_size.toLocaleString()} rows], threshold chosen on 2023, then tested once on 2024
                [{mlRisk.test_size.toLocaleString()} rows, only {mlRisk.test_positive_count} severe delays].
              </p>
            </div>
            <span className="px-2.5 py-1 rounded-full text-[11px] font-mono-tabular bg-ok-bg text-ok-ink font-semibold">
              PR-AUC {(mlRisk.classical_ml.pr_auc * 100).toFixed(2)}% vs Heuristic{' '}
              {(mlRisk.heuristic_baseline.pr_auc * 100).toFixed(2)}%
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="p-3.5 rounded bg-canvas border border-hairline">
              <div className="text-[11px] uppercase tracking-wider text-ink-muted">
                ML PR-AUC / ROC-AUC
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-ok-ink mt-0.5">
                {mlRisk.classical_ml.pr_auc.toFixed(4)} / {mlRisk.classical_ml.roc_auc.toFixed(4)}
              </div>
              <div className="text-[11px] text-ink-secondary">
                {prAucInterval &&
                  `PR-AUC 95% interval ${prAucInterval.ci_low.toFixed(2)} to ${prAucInterval.ci_high.toFixed(2)}`}
              </div>
            </div>

            <div className="p-3.5 rounded bg-canvas border border-hairline">
              <div className="text-[11px] uppercase tracking-wider text-ink-muted">
                Heuristic baseline PR-AUC
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-ink-primary mt-0.5">
                {mlRisk.heuristic_baseline.pr_auc.toFixed(4)}
              </div>
              <div className="text-[11px] text-ink-secondary">
                Region + work-type historical rate
              </div>
            </div>

            <div className="p-3.5 rounded bg-canvas border border-hairline">
              <div className="text-[11px] uppercase tracking-wider text-ink-muted">
                Review threshold (set on 2023)
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-spend mt-0.5">
                {mlRisk.cost_matrix_threshold.tau_star.toFixed(2)}
              </div>
              <div className="text-[11px] text-ink-secondary">
                Flags {mlRisk.cost_matrix_threshold.flagged_count} contracts (
                {mlRisk.cost_matrix_threshold.flagged_rate_pct.toFixed(1)}%) · Recall{' '}
                {(mlRisk.cost_matrix_threshold.recall_at_tau * 100).toFixed(1)}%
                {recallInterval &&
                  ` (95% interval ${(recallInterval.ci_low * 100).toFixed(0)} to ${(recallInterval.ci_high * 100).toFixed(0)}%)`}
              </div>
            </div>

            <div className="p-3.5 rounded bg-canvas border border-hairline">
              <div className="text-[11px] uppercase tracking-wider text-ink-muted">
                Covariate &amp; prediction drift
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-ink-primary mt-0.5">
                PSI{' '}
                {Math.max(...mlRisk.drift_report.map((d) => d.psi)).toFixed(3)} max
              </div>
              <div className="text-[11px] text-ink-secondary">
                {mlRisk.drift_report.filter((d) => d.psi_status === 'stable').length}/
                {mlRisk.drift_report.length} features stable (&lt;=2023 vs 2024)
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div
              className="overflow-x-auto"
              tabIndex={0}
              role="region"
              aria-label="Top high-risk contracts with additive feature drivers"
            >
              <table className="w-full text-left border-collapse text-xs">
                <thead className="bg-subtle text-ink-secondary border-b border-hairline">
                  <tr>
                    <th scope="col" className="py-2 px-3 font-semibold">Contract (2024)</th>
                    <th scope="col" className="py-2 px-3 font-semibold text-right">Risk</th>
                    <th scope="col" className="py-2 px-3 font-semibold">Top additive drivers</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline">
                  {mlRisk.top_risk_explanations.slice(0, 5).map((exp) => (
                    <tr key={exp.contract_id}>
                      <td className="py-2 px-3 font-mono-tabular font-medium text-ink-primary">
                        {exp.contract_id}
                        <div className="text-[11px] text-ink-muted font-sans">
                          {exp.region_key} · PHP {exp.contract_cost_php_m.toFixed(1)}M
                        </div>
                      </td>
                      <td className="py-2 px-3 text-right font-mono-tabular font-semibold text-danger-ink">
                        {(exp.predicted_delay_prob * 100).toFixed(1)}%
                      </td>
                      <td className="py-2 px-3 text-ink-secondary">
                        {exp.top_drivers
                          .slice(0, 2)
                          .map(
                            (d) =>
                              `${d.feature} (${d.contribution >= 0 ? '+' : ''}${(d.contribution * 100).toFixed(1)}pp)`
                          )
                          .join(', ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div
              className="overflow-x-auto"
              tabIndex={0}
              role="region"
              aria-label="Covariate and prediction drift monitor"
            >
              <table className="w-full text-left border-collapse text-xs">
                <thead className="bg-subtle text-ink-secondary border-b border-hairline">
                  <tr>
                    <th scope="col" className="py-2 px-3 font-semibold">Monitored feature</th>
                    <th scope="col" className="py-2 px-3 font-semibold text-right">PSI</th>
                    <th scope="col" className="py-2 px-3 font-semibold text-right">KS stat</th>
                    <th scope="col" className="py-2 px-3 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-hairline">
                  {mlRisk.drift_report.map((d) => (
                    <tr key={d.feature}>
                      <td className="py-2 px-3 font-mono-tabular text-ink-primary">{d.feature}</td>
                      <td className="py-2 px-3 text-right font-mono-tabular">{d.psi.toFixed(4)}</td>
                      <td className="py-2 px-3 text-right font-mono-tabular">
                        {d.ks_statistic.toFixed(4)}
                      </td>
                      <td className="py-2 px-3">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                            d.psi_status === 'stable'
                              ? 'bg-ok-bg text-ok-ink'
                              : 'bg-warn-bg text-warn-ink'
                          }`}
                        >
                          {d.psi_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </article>
      )}

      {evalReport.three_tier_ladder && (
        <article className="ledger-card p-5 space-y-3" aria-labelledby="three-tier-heading">
          <h2 id="three-tier-heading" className="text-sm font-semibold text-ink-primary">
            2. Work-type classification: agreement with 150 rule-derived labels
          </h2>
          <p className="text-xs text-ink-secondary">
            These labels follow the same keyword logic as the Tier 0 rules, so the scores show
            agreement with those rules, not accuracy.
          </p>
          {blindEval && (
            <p className="text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">Blind check:</strong> on{' '}
              {blindEval.sample_size} other random contracts labeled by an AI model without seeing any
              output, the Tier 0 rules score{' '}
              {(blindEval.tier_0_heuristic_rules.accuracy * 100).toFixed(1)}% accuracy (95% interval{' '}
              {(blindEval.tier_0_heuristic_rules.accuracy_ci_95[0] * 100).toFixed(1)}% to{' '}
              {(blindEval.tier_0_heuristic_rules.accuracy_ci_95[1] * 100).toFixed(1)}%) and Tier 1
              scores {(blindEval.tier_1_supervised_nlp_ml.accuracy * 100).toFixed(1)}%. No person has
              checked those labels yet.
            </p>
          )}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="p-3.5 rounded bg-canvas border border-hairline space-y-1">
              <div className="text-xs font-semibold text-ink-primary">
                Tier 0: Rule-Based Heuristic (Non-ML)
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-spend">
                Agreement F1 {(evalReport.three_tier_ladder.tier_0_heuristic_rules.macro_f1 * 100).toFixed(2)}%
              </div>
              <p className="text-[11px] text-ink-secondary">
                Deterministic regex patterns over DPWH naming rules; fast baseline, not a learned
                model.
              </p>
            </div>
            <div className="p-3.5 rounded bg-canvas border border-hairline space-y-1">
              <div className="text-xs font-semibold text-ink-primary">
                Tier 1: Offline Supervised NLP (ML)
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-ok-ink">
                OOF F1 {(evalReport.three_tier_ladder.tier_1_supervised_nlp_ml.out_of_fold_metrics.macro_f1 * 100).toFixed(2)}%
              </div>
              <p className="text-[11px] text-ink-secondary">
                TF-IDF word+char n-grams + Logistic Regression. 70/30 holdout F1{' '}
                {(evalReport.three_tier_ladder.tier_1_supervised_nlp_ml.holdout_split.macro_f1 * 100).toFixed(2)}%
                (zero ContractID overlap verified).
              </p>
            </div>
            <div className="p-3.5 rounded bg-canvas border border-hairline space-y-1">
              <div className="text-xs font-semibold text-ink-primary">
                Tier 2: Pluggable LLM Escalation
              </div>
              <div className="font-mono-tabular text-lg font-semibold text-warn-ink">
                {evalReport.three_tier_ladder.tier_2_llm_escalation.escalated_from_tier1_pct.toFixed(1)}% scoped
              </div>
              <p className="text-[11px] text-ink-secondary">
                Optional Ollama/Gemini/Anthropic adapter strictly for ambiguous/low-confidence rows,
                guarded by taxonomy whitelisting.
              </p>
            </div>
          </div>
        </article>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ledger-card p-5">
          <TermExplainer
            label="Rule agreement (regression gate)"
            term="Macro F1"
            explanation="Macro F1 averages the score across all 6 structure types equally. The labels came from similar keyword rules, so a high score shows the rules are stable, not that they are correct. CI fails if it drops by more than 1 point."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ok-ink">
            {(evalReport.macro_f1 * 100).toFixed(2)}%
          </div>
          <div className="text-xs text-ink-muted mt-1">
            {rulesAgreed} of {evalReport.total_samples} rule-derived labels matched
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Expected calibration error"
            term="Calibration error (ECE)"
            explanation="Average gap between stated confidence and agreement with the rule-derived labels. It does not measure calibration against human judgment."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ink-primary">
            {evalReport.expected_calibration_error.toFixed(4)}
          </div>
          <div className="text-xs text-ink-muted mt-1">5-bin confidence calibration gap</div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Human-review escalation"
            term="4-trigger human review"
            explanation="Any project with confidence below 80%, a PSGC map conflict, cost above ABC, or value >= PHP 100M automatically routes to a human analyst instead of auto-approving."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-warn-ink">
            {evalReport.escalation_rate_pct.toFixed(1)}%
          </div>
          <div className="text-xs text-ink-muted mt-1">
            {evalReport.escalation_count} of {evalReport.total_samples} routed to review queue
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Rule and label mismatches"
            term="Safe fallback on errors"
            explanation="Rows where the rules disagree with the stored label. Low-confidence rows go to a human reviewer. These are disagreements with rule-derived labels, not confirmed errors."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-danger-ink">
            {evalReport.error_count}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            Sent to human review when confidence is below 80%
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-ink-primary">6x6 rule agreement matrix</h2>
          <p className="text-xs text-ink-secondary mt-0.5 mb-3">
            Diagonal cells show where the rules match 150 rule-derived labels on real contracts (25
            per structure type).
          </p>
          <EChartBox
            option={confusionOption}
            height={340}
            ariaLabel="6 by 6 heatmap confusion matrix comparing rule-derived labels against predicted flood-control work types"
          />
        </article>

        <article className="ledger-card p-5 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-ink-primary">
              Interactive triage and escalation simulator
            </h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Test the 6-class classifier and 4-trigger human-review policy (confidence &lt; 0.80,
              PSGC mismatch, over ABC, or &gt;= PHP 100M).
            </p>
          </div>

          <form onSubmit={handleTriage} className="space-y-3">
            <div>
              <label htmlFor="triage-desc" className="block text-xs font-medium text-ink-secondary mb-1">
                Project description
              </label>
              <textarea
                id="triage-desc"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
                className="w-full p-2.5 rounded border border-hairline bg-card text-sm text-ink-primary"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <CurrencyInput
                id="triage-abc"
                label="ABC (PHP)"
                value={abcPhp}
                onChange={setAbcPhp}
                placeholder="PHP 95,000,000.00"
              />
              <CurrencyInput
                id="triage-cost"
                label="Contract cost (PHP)"
                value={costPhp}
                onChange={setCostPhp}
                placeholder="PHP 102,000,000.00"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <label className="inline-flex items-center gap-2 text-xs text-ink-primary cursor-pointer min-h-[44px]">
                <input
                  type="checkbox"
                  checked={psgcMismatch}
                  onChange={(e) => setPsgcMismatch(e.target.checked)}
                />
                <span>Simulate PSGC region mismatch</span>
              </label>

              <button
                type="submit"
                disabled={submitting}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold hover:opacity-90 cursor-pointer disabled:opacity-50"
              >
                {submitting ? 'Running triage...' : 'Run triage'}
              </button>
            </div>
          </form>

          {apiNotice && (
            <div role="status" className="p-2.5 rounded bg-warn-bg text-warn-ink text-xs">
              {apiNotice}
            </div>
          )}

          {result && (
            <div className="p-4 rounded bg-canvas border border-hairline space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-sm font-semibold text-ink-primary">
                  {formatClassLabel(result.predicted_class)}
                </div>
                <span className="font-mono-tabular text-xs font-semibold text-spend">
                  Confidence {(result.confidence * 100).toFixed(1)}%
                </span>
              </div>
              <p className="text-xs text-ink-secondary">{result.rationale}</p>
              <div className="flex flex-wrap items-center gap-1.5 pt-1">
                {result.needs_human_review ? (
                  <>
                    <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-warn-bg text-warn-ink">
                      Human review required
                    </span>
                    {result.escalation_reasons.map((reason) => (
                      <span
                        key={reason}
                        className="px-2 py-0.5 rounded-full text-[11px] font-mono-tabular bg-danger-bg text-danger-ink"
                      >
                        {reason}
                      </span>
                    ))}
                  </>
                ) : (
                  <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-ok-bg text-ok-ink">
                    Auto-approved
                  </span>
                )}
              </div>
            </div>
          )}
        </article>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="p-5 border-b border-hairline">
          <h2 className="text-sm font-semibold text-ink-primary">Per-class rule agreement</h2>
          <p className="text-xs text-ink-secondary mt-0.5">
            Balanced 25-row support per class from{' '}
            <code className="font-mono-tabular">eval/labeled_projects.jsonl</code>.
          </p>
        </div>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Per-class evaluation metrics table"
        >
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-subtle text-ink-secondary border-b border-hairline">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">
                  Work-type class
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Precision
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Recall
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  F1 score
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Support
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {Object.entries(evalReport.per_class).map(([cls, m]) => (
                <tr key={cls}>
                  <td className="py-2.5 px-4 font-medium text-ink-primary">
                    {formatClassLabel(cls)}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {(m.precision * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {(m.recall * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular font-semibold text-spend">
                    {(m.f1 * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">{m.support}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>

      <article className="ledger-card p-5 space-y-4" aria-labelledby="hybrid-search-heading">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 id="hybrid-search-heading" className="text-sm font-semibold text-ink-primary">
              3. Full-corpus contract search (BM25)
            </h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Benchmarked over{' '}
              <strong className="font-mono-tabular">
                {(searchEval?.ir_eval.corpus_size ?? projects.length).toLocaleString()}
              </strong>{' '}
              real DPWH contracts with {searchEval?.ir_eval.query_count ?? 15} test queries. BM25 matches
              exact words, which suits river and barangay names. Adding dense vectors lowered recall,
              so hybrid search stays an API experiment.
            </p>
          </div>
          {searchEval && (
            <div className="flex flex-wrap gap-2 text-xs font-mono-tabular">
              <span className="px-2.5 py-1 rounded bg-ok-bg text-ok-ink font-semibold">
                BM25 R@5{' '}
                {((searchEval.ir_eval.comparison?.bm25_only.recall_at_5 ?? searchEval.ir_eval.recall_at_5) * 100).toFixed(1)}%
              </span>
              <span className="px-2.5 py-1 rounded bg-subtle text-ink-primary font-semibold">
                Dense SVD R@5{' '}
                {((searchEval.ir_eval.comparison?.dense_only.recall_at_5 ?? 0) * 100).toFixed(1)}%
              </span>
              <span className="px-2.5 py-1 rounded bg-subtle text-ink-primary font-semibold">
                Hybrid RRF R@5 {(searchEval.ir_eval.recall_at_5 * 100).toFixed(1)}%
              </span>
            </div>
          )}
        </div>

        <form onSubmit={handleHybridSearch} className="flex flex-wrap gap-2">
          <label htmlFor="hybrid-search-input" className="sr-only">
            Search Philippine flood-control contracts
          </label>
          <input
            id="hybrid-search-input"
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Try a ContractID (22PL0026) or concept (pumping station Navotas)"
            className="flex-1 min-w-[240px] min-h-[44px] px-3 rounded border border-hairline bg-canvas text-sm text-ink-primary"
          />
          <button
            type="submit"
            disabled={searchLoading}
            className="min-h-[44px] px-4 rounded bg-spend text-white text-sm font-medium hover:opacity-95 disabled:opacity-60"
          >
            {searchLoading ? 'Searching...' : 'Search contracts'}
          </button>
        </form>

        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Contract search results">
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-subtle text-ink-secondary border-b border-hairline">
              <tr>
                <th scope="col" className="py-2 px-3 font-semibold">Contract ID</th>
                <th scope="col" className="py-2 px-3 font-semibold">Region</th>
                <th scope="col" className="py-2 px-3 font-semibold">Project description</th>
                <th scope="col" className="py-2 px-3 font-semibold text-right">Cost</th>
                <th scope="col" className="py-2 px-3 font-semibold text-right">BM25</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {searchHits.map((hit) => (
                <tr key={hit.contract_id} className="align-top">
                  <td className="py-2 px-3 font-mono-tabular font-medium text-ink-primary">
                    {hit.contract_id}
                  </td>
                  <td className="py-2 px-3 text-ink-secondary">{hit.region_key}</td>
                  <td className="py-2 px-3 text-ink-primary">{hit.project_description}</td>
                  <td className="py-2 px-3 text-right font-mono-tabular text-ink-secondary">
                    {formatPhpCompact(hit.contract_cost_php)}
                  </td>
                  <td className="py-2 px-3 text-right font-mono-tabular text-spend">
                    {hit.bm25_score.toFixed(2)}
                  </td>
                </tr>
              ))}
              {searchHits.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-4 px-3 text-center text-ink-muted">
                    Enter a contract ID, river, barangay, or flood-control concept to search.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}
