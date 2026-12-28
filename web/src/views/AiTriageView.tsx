import { useMemo, useState } from 'react';
import type * as echarts from 'echarts';
import { EChartBox } from '../components/EChartBox';
import type { EvalReport, TriageOutput } from '../types';
import { formatClassLabel, runOfflineTriageClient } from '../utils/format';

interface AiTriageViewProps {
  evalReport: EvalReport;
  liveApiBaseUrl: string;
}

export function AiTriageView({ evalReport, liveApiBaseUrl }: AiTriageViewProps) {
  const [description, setDescription] = useState(
    'Construction of Flood Mitigation Structure with Desilting along Bulacao River, Cebu City'
  );
  const typeOfWork = 'Construction of Flood Mitigation Structure';
  const [abcPhp, setAbcPhp] = useState('95000000');
  const [costPhp, setCostPhp] = useState('102000000');
  const [psgcMismatch, setPsgcMismatch] = useState(false);
  const [result, setResult] = useState<TriageOutput | null>(() =>
    runOfflineTriageClient({
      project_description:
        'Construction of Flood Mitigation Structure with Desilting along Bulacao River, Cebu City',
      type_of_work: 'Construction of Flood Mitigation Structure',
      abc_php: 95000000,
      contract_cost_php: 102000000,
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
        backgroundColor: '#FFFFFF',
        borderColor: '#E4E2DC',
        textStyle: { color: '#14171A', fontFamily: 'JetBrains Mono, monospace', fontSize: 12 },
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
        axisLabel: { color: '#4F565E', fontSize: 10, interval: 0 },
      },
      yAxis: {
        type: 'category',
        data: shortLabels,
        inverse: true,
        axisLabel: { color: '#4F565E', fontSize: 10 },
      },
      visualMap: {
        min: 0,
        max: maxVal,
        show: false,
        inRange: { color: ['#F8F7F4', '#DCEAF7', '#1B5E9E'] },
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
            color: '#14171A',
          },
          itemStyle: { borderColor: '#FFFFFF', borderWidth: 2 },
        },
      ],
    };
  }, [evalReport]);

  const handleTriage = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setApiNotice(null);
    const payload = {
      project_description: description,
      type_of_work: typeOfWork,
      abc_php: Number(abcPhp) || 0,
      contract_cost_php: Number(costPhp) || 0,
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

  return (
    <section aria-labelledby="ai-heading" className="space-y-6">
      <div className="space-y-1">
        <h1 id="ai-heading" className="font-editorial text-2xl sm:text-3xl font-semibold text-[#14171A]">
          AI evaluation and human-in-the-loop triage lab
        </h1>
        <p className="text-sm text-[#4F565E]">
          Evaluated on {evalReport.total_samples} stratified real DPWH projects across 6 structural work-type classes (ADR-0003).
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Macro F1 (regression gate)</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#1E603A]">
            {(evalReport.macro_f1 * 100).toFixed(2)}%
          </div>
          <div className="text-xs text-[#697077] mt-1">
            Accuracy {(evalReport.accuracy * 100).toFixed(1)}% across 6 classes
          </div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Expected calibration error</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#14171A]">
            {evalReport.expected_calibration_error.toFixed(4)}
          </div>
          <div className="text-xs text-[#697077] mt-1">5-bin confidence calibration gap</div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Human-review escalation</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#92400E]">
            {evalReport.escalation_rate_pct.toFixed(1)}%
          </div>
          <div className="text-xs text-[#697077] mt-1">
            {evalReport.escalation_count} of {evalReport.total_samples} routed to review queue
          </div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Misclassified slices</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#991B1B]">
            {evalReport.error_count}
          </div>
          <div className="text-xs text-[#697077] mt-1">Logged for error analysis and rubric refinement</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-[#14171A]">
            6x6 evaluation confusion matrix
          </h2>
          <p className="text-xs text-[#4F565E] mt-0.5 mb-3">
            Rows show human-verified gold labels; columns show offline baseline predictions.
          </p>
          <EChartBox
            option={confusionOption}
            height={340}
            ariaLabel="6 by 6 heatmap confusion matrix comparing gold labels against predicted flood-control work types"
          />
        </article>

        <article className="ledger-card p-5 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-[#14171A]">
              Interactive triage and escalation simulator
            </h2>
            <p className="text-xs text-[#4F565E] mt-0.5">
              Test the 6-class classifier and 4-trigger human-review policy (confidence &lt; 0.80, PSGC mismatch, over ABC, or &gt;= PHP 100M).
            </p>
          </div>

          <form onSubmit={handleTriage} className="space-y-3">
            <div>
              <label htmlFor="triage-desc" className="block text-xs font-medium text-[#4F565E] mb-1">
                Project description
              </label>
              <textarea
                id="triage-desc"
                rows={2}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                required
                className="w-full p-2.5 rounded border border-[#E4E2DC] bg-white text-sm text-[#14171A]"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="triage-abc" className="block text-xs font-medium text-[#4F565E] mb-1">
                  ABC (PHP)
                </label>
                <input
                  id="triage-abc"
                  type="number"
                  value={abcPhp}
                  onChange={(e) => setAbcPhp(e.target.value)}
                  className="w-full min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white font-mono-tabular text-sm"
                />
              </div>
              <div>
                <label htmlFor="triage-cost" className="block text-xs font-medium text-[#4F565E] mb-1">
                  Contract cost (PHP)
                </label>
                <input
                  id="triage-cost"
                  type="number"
                  value={costPhp}
                  onChange={(e) => setCostPhp(e.target.value)}
                  className="w-full min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white font-mono-tabular text-sm"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <label className="inline-flex items-center gap-2 text-xs text-[#14171A] cursor-pointer min-h-[44px]">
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
                className="min-h-[44px] px-4 rounded bg-[#14171A] text-white text-xs font-semibold hover:bg-[#2F3437] cursor-pointer disabled:opacity-50"
              >
                {submitting ? 'Running triage...' : 'Run triage'}
              </button>
            </div>
          </form>

          {apiNotice && (
            <div role="status" className="p-2.5 rounded bg-[#FEF3C7] text-[#92400E] text-xs">
              {apiNotice}
            </div>
          )}

          {result && (
            <div className="p-4 rounded bg-[#F8F7F4] border border-[#E4E2DC] space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-sm font-semibold text-[#14171A]">
                  {formatClassLabel(result.predicted_class)}
                </div>
                <span className="font-mono-tabular text-xs font-semibold text-[#1B5E9E]">
                  Confidence {(result.confidence * 100).toFixed(1)}%
                </span>
              </div>
              <p className="text-xs text-[#4F565E]">{result.rationale}</p>
              <div className="flex flex-wrap items-center gap-1.5 pt-1">
                {result.needs_human_review ? (
                  <>
                    <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#FEF3C7] text-[#92400E]">
                      Human review required
                    </span>
                    {result.escalation_reasons.map((reason) => (
                      <span
                        key={reason}
                        className="px-2 py-0.5 rounded-full text-[11px] font-mono-tabular bg-[#FEE2E2] text-[#991B1B]"
                      >
                        {reason}
                      </span>
                    ))}
                  </>
                ) : (
                  <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#E6F4EA] text-[#1E603A]">
                    Auto-approved
                  </span>
                )}
              </div>
            </div>
          )}
        </article>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="p-5 border-b border-[#E4E2DC]">
          <h2 className="text-sm font-semibold text-[#14171A]">Per-class evaluation metrics</h2>
          <p className="text-xs text-[#4F565E] mt-0.5">
            Balanced 25-row support per class from `eval/labeled_projects.jsonl`.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC]">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">Work-type class</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Precision</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Recall</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">F1 score</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E4E2DC]">
              {Object.entries(evalReport.per_class).map(([cls, m]) => (
                <tr key={cls}>
                  <td className="py-2.5 px-4 font-medium text-[#14171A]">
                    {formatClassLabel(cls)}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {(m.precision * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {(m.recall * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular font-semibold text-[#1B5E9E]">
                    {(m.f1 * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">{m.support}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}
