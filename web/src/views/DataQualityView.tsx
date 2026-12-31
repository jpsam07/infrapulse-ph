import { useState } from 'react';
import { TermExplainer } from '../components/TermExplainer';
import type { DqData, LineageManifest, SearchEvalBundle, SummaryData } from '../types';

interface DataQualityViewProps {
  dq: DqData;
  summary: SummaryData;
  lineage: LineageManifest | null;
  searchEval: SearchEvalBundle | null;
}

export function DataQualityView({ dq, summary, lineage, searchEval }: DataQualityViewProps) {
  const modelNames = lineage ? Object.keys(lineage.models) : [];
  const [selectedModel, setSelectedModel] = useState(modelNames[0] ?? 'silver_flood_projects');

  const latestRun = dq.runs[0];
  const provenanceEntries = summary.provenance ? Object.entries(summary.provenance.sources) : [];

  return (
    <section aria-labelledby="dq-heading" className="space-y-6">
      <div className="space-y-1">
        <h1
          id="dq-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          Data quality, provenance, and lineage monitor
        </h1>
        <p className="text-sm text-ink-secondary">
          Every public spreadsheet passes 6 automated checks: broken math stops in Quarantine, while
          real-world budget and geography anomalies stay visible for public audit.
        </p>
      </div>

      {latestRun && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="ledger-card p-5">
            <TermExplainer
              label="Latest SLA status"
              term="SLA status"
              explanation="Service Level Agreement quality gate. PASS means quarantine stays under 5.0%, PSGC mismatches stay under 2.0%, and over-ABC contracts stay under 10.0%."
            />
            <div className="mt-2">
              <span
                className={`inline-block px-2.5 py-1 rounded-full text-xs uppercase tracking-wider font-semibold ${
                  latestRun.sla_status === 'PASS'
                    ? 'bg-ok-bg text-ok-ink'
                    : latestRun.sla_status === 'WARN'
                      ? 'bg-warn-bg text-warn-ink'
                      : 'bg-danger-bg text-danger-ink'
                }`}
              >
                {latestRun.sla_status}
              </span>
            </div>
            <div className="text-xs text-ink-muted font-mono-tabular mt-2">{latestRun.batch_id}</div>
          </div>

          <div className="ledger-card p-5">
            <TermExplainer
              label="Quarantine rate"
              term="Quarantine"
              explanation="Isolated holding table for mathematically broken rows (missing IDs, duplicate GlobalID, negative cost, or completion date before start date) so totals stay accurate."
            />
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ink-primary">
              {latestRun.quarantine_rate_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-ink-muted mt-1">
              {latestRun.quarantined_rows} blocked of {latestRun.bronze_rows.toLocaleString()} raw
              Bronze rows (SLA &lt;= 5.0%)
            </div>
          </div>

          <div className="ledger-card p-5">
            <TermExplainer
              label="PSGC mismatch rate"
              term="PSGC mismatch"
              explanation="Contracts where the reported region contradicts the official Philippine Statistics Authority region for that province (for example, Roxas, Palawan tagged under Isabela)."
            />
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-warn-ink">
              {latestRun.psgc_mismatch_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-ink-muted mt-1">
              {latestRun.psgc_mismatch_count} projects (warn threshold &gt; 2.0%)
            </div>
          </div>

          <div className="ledger-card p-5">
            <TermExplainer
              label="Cost exceeds ABC rate"
              term="Cost exceeds ABC"
              explanation="Under Philippine procurement law (RA 9184 and RA 12009), the Approved Budget for the Contract (ABC) is the legal maximum bid ceiling. These rows stay visible for audit."
            />
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-danger-ink">
              {latestRun.cost_exceeds_abc_pct.toFixed(2)}%
            </div>
            <div className="text-xs text-ink-muted mt-1">
              {latestRun.cost_exceeds_abc_count} projects (warn threshold &gt; 10.0%)
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card overflow-hidden">
          <div className="p-5 border-b border-hairline">
            <h2 className="text-sm font-semibold text-ink-primary">DQ findings by rule</h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Non-blocking hygiene signals logged in <code className="font-mono-tabular">dq_findings</code>;
              blocking defects isolate to <code className="font-mono-tabular">quarantine_projects</code>.
            </p>
          </div>
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-subtle text-ink-secondary border-b border-hairline">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">
                  Rule
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold">
                  Severity
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Rows
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {dq.rule_counts.map((rc) => (
                <tr key={rc.rule_name}>
                  <td className="py-2.5 px-4 font-mono-tabular text-ink-primary">{rc.rule_name}</td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium ${
                        rc.severity === 'ERROR'
                          ? 'bg-danger-bg text-danger-ink'
                          : rc.severity === 'WARN'
                            ? 'bg-warn-bg text-warn-ink'
                            : 'bg-subtle text-ink-secondary'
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
          <div className="p-5 border-b border-hairline">
            <h2 className="text-sm font-semibold text-ink-primary">SHA-256 provenance manifest</h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Cryptographic digests captured by <code className="font-mono-tabular">infrapulse fetch</code>{' '}
              and validated by Pydantic v2 contracts.
            </p>
          </div>
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="SHA-256 provenance manifest table"
          >
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-subtle text-ink-secondary border-b border-hairline">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Source file
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                    Records
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    SHA-256 prefix
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {provenanceEntries.map(([name, meta]) => (
                  <tr key={name}>
                    <td className="py-2.5 px-4 font-mono-tabular text-ink-primary">{name}</td>
                    <td className="py-2.5 px-4 text-right font-mono-tabular">
                      {meta.records.toLocaleString()}
                    </td>
                    <td className="py-2.5 px-4 font-mono-tabular text-xs text-ink-secondary">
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
          <div className="p-5 border-b border-hairline flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-ink-primary">Column-level lineage explorer</h2>
              <p className="text-xs text-ink-secondary mt-0.5">
                Trace Silver and Gold columns back to upstream Bronze fields and transformation rules.
              </p>
            </div>
            <label className="text-xs text-ink-secondary flex items-center gap-2">
              <span>Model</span>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="min-h-[44px] px-3 rounded border border-hairline bg-card text-xs font-mono-tabular text-ink-primary"
              >
                {modelNames.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="Column-level lineage table"
          >
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-subtle text-ink-secondary border-b border-hairline">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Target column
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Upstream sources
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Transformation
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {Object.entries(lineage.models[selectedModel]?.columns ?? {}).map(([col, spec]) => (
                  <tr key={col} className="align-top">
                    <td className="py-2.5 px-4 font-mono-tabular font-medium text-ink-primary">
                      {col}
                    </td>
                    <td className="py-2.5 px-4 font-mono-tabular text-xs text-spend">
                      {spec.upstream.join(', ')}
                    </td>
                    <td className="py-2.5 px-4 text-ink-secondary">{spec.transformation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      )}

      {searchEval && (
        <article className="ledger-card p-5 space-y-3" aria-labelledby="gov-receipts-heading">
          <div>
            <h2 id="gov-receipts-heading" className="text-sm font-semibold text-ink-primary">
              Lakehouse governance, IaC, and applied-AI receipts
            </h2>
            <p className="text-xs text-ink-secondary mt-0.5">
              Verified Two-Tier FOSS contracts across Phases 10 to 12.
            </p>
          </div>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">ODCS v3 contract</dt>
              <dd className="font-mono-tabular text-ink-secondary mt-0.5">
                {searchEval.governance.odcs_contract}
              </dd>
            </div>
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">Financial integrity</dt>
              <dd className="font-mono-tabular text-ink-secondary mt-0.5">
                {searchEval.governance.monetary_precision}
              </dd>
            </div>
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">OpenLineage runtime</dt>
              <dd className="text-ink-secondary mt-0.5">{searchEval.governance.openlineage_spec}</dd>
            </div>
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">OPA Rego RBAC</dt>
              <dd className="font-mono-tabular text-ink-secondary mt-0.5">
                {searchEval.governance.opa_policy}
              </dd>
            </div>
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">OLTP and vector store</dt>
              <dd className="text-ink-secondary mt-0.5">{searchEval.governance.oltp_vector_store}</dd>
            </div>
            <div className="p-3 rounded bg-subtle">
              <dt className="font-semibold text-ink-primary">Feature lineage and MLflow</dt>
              <dd className="text-ink-secondary mt-0.5">{searchEval.governance.ml_tracking}</dd>
            </div>
          </dl>
        </article>
      )}
    </section>
  );
}
