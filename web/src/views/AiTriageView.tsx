import { useMemo, useState } from 'react';
import type * as echarts from 'echarts';
import { CurrencyInput } from '../components/CurrencyInput';
import { EChartBox } from '../components/EChartBox';
import { TermExplainer } from '../components/TermExplainer';
import type { ChartPalette } from '../hooks/useTheme';
import type {
  EvalReport,
  HybridSearchHit,
  ProjectRecord,
  SearchEvalBundle,
  TriageOutput,
} from '../types';
import { formatClassLabel, formatPhpCompact, runOfflineTriageClient } from '../utils/format';
import { runClientHybridSearch } from '../utils/hybridSearch';

interface AiTriageViewProps {
  evalReport: EvalReport;
  projects: ProjectRecord[];
  searchEval: SearchEvalBundle | null;
  liveApiBaseUrl: string;
  chartPalette: ChartPalette;
}

export function AiTriageView({
  evalReport,
  projects,
  searchEval,
  liveApiBaseUrl,
  chartPalette,
}: AiTriageViewProps) {
  const [searchQuery, setSearchQuery] = useState('riverbank slope stabilization Taguig');
  const [searchHits, setSearchHits] = useState<HybridSearchHit[]>(() =>
    runClientHybridSearch('riverbank slope stabilization Taguig', projects, 6)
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
          return `Gold: ${evalReport.confusion_matrix.labels[goldIdx]}<br/>Pred: ${evalReport.confusion_matrix.labels[predIdx]}<br/>Count: ${count}`;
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
          `${liveApiBaseUrl.replace(/\/$/, '')}/api/v1/search/hybrid?q=${encodeURIComponent(q)}&limit=6`
        );
        if (resp.ok) {
          const data = (await resp.json()) as { items: HybridSearchHit[] };
          setSearchHits(data.items);
          setSearchLoading(false);
          return;
        }
      } catch {
        // Fall back to zero-backend client-side hybrid search.
      }
    }
    setSearchHits(runClientHybridSearch(q, projects, 6));
    setSearchLoading(false);
  };

  return (
    <section aria-labelledby="ai-heading" className="space-y-6">
      <div className="space-y-1">
        <h1
          id="ai-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          AI evaluation and human-in-the-loop triage lab
        </h1>
        <p className="text-sm text-ink-secondary">
          Nearly two-thirds of raw DPWH rows share one generic label. This classifier sorts project
          descriptions into 6 physical flood-control structures and routes risky or uncertain rows
          to human reviewers ({evalReport.total_samples} real test projects).
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ledger-card p-5">
          <TermExplainer
            label="Macro F1 (regression gate)"
            term="Macro F1"
            explanation="Equal-weighted average accuracy across all 6 structure types so rare categories like dikes count just as much as common revetments. CI fails if this drops by more than 1 point."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ok-ink">
            {(evalReport.macro_f1 * 100).toFixed(2)}%
          </div>
          <div className="text-xs text-ink-muted mt-1">
            Accuracy {(evalReport.accuracy * 100).toFixed(1)}% across 6 classes
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Expected calibration error"
            term="Calibration error (ECE)"
            explanation="Average gap between the model's stated confidence and its actual accuracy. Our model is slightly cautious (under-confident), which safely routes borderline cases to people."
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
            label="Misclassified slices"
            term="Safe fallback on errors"
            explanation="All 3 misses on the 150-project test set fell back to 'multi_scope_unclear' at 68% confidence, so 100% of mistakes automatically asked a human reviewer."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-danger-ink">
            {evalReport.error_count}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            All 3 fell below 80% and escalated safely
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-ink-primary">6x6 evaluation confusion matrix</h2>
          <p className="text-xs text-ink-secondary mt-0.5 mb-3">
            Diagonal cells show exact matches against 150 hand-verified real contracts (25 per
            structure type). All 3 off-diagonal misses routed safely to human review.
          </p>
          <EChartBox
            option={confusionOption}
            height={340}
            ariaLabel="6 by 6 heatmap confusion matrix comparing gold labels against predicted flood-control work types"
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
          <h2 className="text-sm font-semibold text-ink-primary">Per-class evaluation metrics</h2>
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
              Hybrid Semantic Search (BM25 + dense embeddings + RRF)
            </h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Fuses exact lexical matching (ContractID, barangay, river) with conceptual domain
              similarity via Reciprocal Rank Fusion (<code className="font-mono-tabular">k = 60</code>).
            </p>
          </div>
          {searchEval && (
            <div className="flex flex-wrap gap-3 text-xs font-mono-tabular">
              <span className="px-2.5 py-1 rounded bg-ok-bg text-ok-ink font-semibold">
                Recall@5 {(searchEval.ir_eval.recall_at_5 * 100).toFixed(1)}%
              </span>
              <span className="px-2.5 py-1 rounded bg-ok-bg text-ok-ink font-semibold">
                MRR {(searchEval.ir_eval.mrr * 100).toFixed(1)}%
              </span>
              <span className="px-2.5 py-1 rounded bg-ok-bg text-ok-ink font-semibold">
                NDCG@5 {(searchEval.ir_eval.ndcg_at_5 * 100).toFixed(1)}%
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

        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Hybrid search results">
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-subtle text-ink-secondary border-b border-hairline">
              <tr>
                <th scope="col" className="py-2 px-3 font-semibold">Contract ID</th>
                <th scope="col" className="py-2 px-3 font-semibold">Region</th>
                <th scope="col" className="py-2 px-3 font-semibold">Project description</th>
                <th scope="col" className="py-2 px-3 font-semibold text-right">Cost</th>
                <th scope="col" className="py-2 px-3 font-semibold text-right">RRF</th>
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
                    {hit.rrf_score.toFixed(4)}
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
