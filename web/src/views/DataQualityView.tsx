import { useState } from 'react';
import type { DqData, LineageManifest, SummaryData } from '../types';

interface DataQualityViewProps {
  dq: DqData;
  summary: SummaryData;
  lineage: LineageManifest | null;
}

export function DataQualityView({ dq, summary, lineage }: DataQualityViewProps) {
  const modelNames = lineage ? Object.keys(lineage.models) : [];
  const [selectedModel, setSelectedModel] = useState(modelNames[0] ?? 'silver_flood_projects');

  const latestRun = dq.runs[0];
  const provenanceEntries = summary.provenance
    ? Object.entries(summary.provenance.sources)
    : [];

  return (
    <section aria-labelledby="dq-heading" className="space-y-6">
      <div className="space-y-1">
        <h1 id="dq-heading" className="font-editorial text-2xl sm:text-3xl font-semibold text-[#14171A]">
          Data quality, provenance, and lineage monitor
        </h1>
        <p className="text-sm text-[#4F565E]">
          6-rule DQ gate outcomes, ADR-0002 SLA scorecard history, SHA-256 source digests, and column-level lineage.
        </p>
      </div>

      {latestRun && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="ledger-card p-5">
            <div className="text-xs font-medium text-[#4F565E]">Latest SLA status</div>
            <div className="mt-2">
              <span
                className={`inline-block px-2.5 py-1 rounded-full text-xs uppercase tracking-wider font-semibold ${
                  latestRun.sla_status === 'PASS'
                    ? 'bg-[#E6F4EA] text-[#1E603A]'
                    : latestRun.sla_status === 'WARN'
                      ? 'bg-[#FEF3C7] text-[#92400E]'
                      : 'bg-[#FEE2E2] text-[#991B1B]'
                }`}
              >
                {latestRun.sla_status}
              </span>
            </div>
            <div className="text-xs text-[#697077] font-mono-tabular mt-2">{latestRun.batch_id}</div>
          </div>

          <div className="ledger-card p-5">
            <div className="text-xs font-medium text-[#4F565E]">Quarantine rate</div>
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#14171A]">
              {latestRun.quarantine_rate_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-[#697077] mt-1">
              {latestRun.quarantined_rows} blocked of {latestRun.bronze_rows.toLocaleString()} Bronze rows (SLA &lt;= 5.0%)
            </div>
          </div>

          <div className="ledger-card p-5">
            <div className="text-xs font-medium text-[#4F565E]">PSGC mismatch rate</div>
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#92400E]">
              {latestRun.psgc_mismatch_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-[#697077] mt-1">
              {latestRun.psgc_mismatch_count} projects (warn threshold &gt; 2.0%)
            </div>
          </div>

          <div className="ledger-card p-5">
            <div className="text-xs font-medium text-[#4F565E]">Cost exceeds ABC rate</div>
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#991B1B]">
              {latestRun.cost_exceeds_abc_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-[#697077] mt-1">
              {latestRun.cost_exceeds_abc_count} projects (warn threshold &gt; 10.0%)
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card overflow-hidden">
          <div className="p-5 border-b border-[#E4E2DC]">
            <h2 className="text-sm font-semibold text-[#14171A]">DQ findings by rule</h2>
            <p className="text-xs text-[#4F565E] mt-0.5">
              Non-blocking hygiene signals logged in `dq_findings`; blocking defects isolate to `quarantine_projects`.
            </p>
          </div>
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC]">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">Rule</th>
                <th scope="col" className="py-2.5 px-4 font-semibold">Severity</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Rows</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E4E2DC]">
              {dq.rule_counts.map((rc) => (
                <tr key={rc.rule_name}>
                  <td className="py-2.5 px-4 font-mono-tabular text-[#14171A]">{rc.rule_name}</td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium ${
                        rc.severity === 'ERROR'
                          ? 'bg-[#FEE2E2] text-[#991B1B]'
                          : rc.severity === 'WARN'
                            ? 'bg-[#FEF3C7] text-[#92400E]'
                            : 'bg-[#F2F0EC] text-[#4F565E]'
                      }`}
                    >
                      {rc.severity}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {rc.count.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </article>

        <article className="ledger-card overflow-hidden">
          <div className="p-5 border-b border-[#E4E2DC]">
            <h2 className="text-sm font-semibold text-[#14171A]">SHA-256 provenance manifest</h2>
            <p className="text-xs text-[#4F565E] mt-0.5">
              Cryptographic digests captured by `infrapulse fetch` and validated by Pydantic v2 contracts.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC]">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Source file</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold text-right">Records</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">SHA-256 prefix</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E4E2DC]">
                {provenanceEntries.map(([name, meta]) => (
                  <tr key={name}>
                    <td className="py-2.5 px-4 font-mono-tabular text-[#14171A]">{name}</td>
                    <td className="py-2.5 px-4 text-right font-mono-tabular">
                      {meta.records.toLocaleString()}
                    </td>
                    <td className="py-2.5 px-4 font-mono-tabular text-xs text-[#4F565E]">
                      {meta.sha256.slice(0, 16)}...
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      </div>

      {lineage && (
        <article className="ledger-card overflow-hidden">
          <div className="p-5 border-b border-[#E4E2DC] flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-[#14171A]">Column-level lineage explorer</h2>
              <p className="text-xs text-[#4F565E] mt-0.5">
                Trace Silver and Gold columns back to upstream Bronze fields and transformation rules.
              </p>
            </div>
            <label className="text-xs text-[#4F565E] flex items-center gap-2">
              <span>Model</span>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white text-xs font-mono-tabular text-[#14171A]"
              >
                {modelNames.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC]">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Target column</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Upstream sources</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Transformation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E4E2DC]">
                {Object.entries(lineage.models[selectedModel]?.columns ?? {}).map(([col, spec]) => (
                  <tr key={col} className="align-top">
                    <td className="py-2.5 px-4 font-mono-tabular font-medium text-[#14171A]">
                      {col}
                    </td>
                    <td className="py-2.5 px-4 font-mono-tabular text-xs text-[#1B5E9E]">
                      {spec.upstream.join(', ')}
                    </td>
                    <td className="py-2.5 px-4 text-[#4F565E]">{spec.transformation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      )}
    </section>
  );
}
