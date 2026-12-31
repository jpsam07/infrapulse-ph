import { useEffect, useMemo, useState } from 'react';
import { SearchableCombobox, type ComboboxOption } from '../components/SearchableCombobox';
import type { AnomalyFilter, ProjectDeepLinkFilter, ProjectRecord } from '../types';
import { formatPhpCompact } from '../utils/format';

interface ProjectsViewProps {
  projects: ProjectRecord[];
  initialFilter?: ProjectDeepLinkFilter | null;
}

type SortField = 'contract_cost_php' | 'budget_variance_pct' | 'infra_year';

function matchesBaseFilters(
  p: ProjectRecord,
  filters: {
    region: string;
    year: string;
    anomaly: AnomalyFilter;
    province: string;
    contractor: string;
    contractId: string;
    description: string;
  },
  exclude?: 'province' | 'contractor' | 'contractId' | 'description'
): boolean {
  if (filters.region !== 'ALL' && p.region_key !== filters.region) return false;
  if (filters.year !== 'ALL' && String(p.infra_year) !== filters.year) return false;
  if (filters.anomaly === 'psgc' && !p.has_psgc_region_mismatch) return false;
  if (filters.anomaly === 'over_abc' && p.contract_cost_php <= p.abc_php) return false;
  if (filters.anomaly === 'high_value' && p.contract_cost_php < 100_000_000) return false;
  if (exclude !== 'province' && filters.province && p.province_reported !== filters.province) {
    return false;
  }
  if (
    exclude !== 'contractor' &&
    filters.contractor &&
    p.contractor_clean !== filters.contractor
  ) {
    return false;
  }
  if (
    exclude !== 'contractId' &&
    filters.contractId &&
    p.contract_id !== filters.contractId
  ) {
    return false;
  }
  if (
    exclude !== 'description' &&
    filters.description &&
    p.project_description !== filters.description
  ) {
    return false;
  }
  return true;
}

export function ProjectsView({ projects, initialFilter }: ProjectsViewProps) {
  const [region, setRegion] = useState(initialFilter?.region ?? 'ALL');
  const [year, setYear] = useState('ALL');
  const [anomaly, setAnomaly] = useState<AnomalyFilter>(initialFilter?.anomaly ?? 'all');
  const [province, setProvince] = useState(initialFilter?.province ?? '');
  const [contractor, setContractor] = useState('');
  const [contractId, setContractId] = useState(initialFilter?.contractId ?? '');
  const [description, setDescription] = useState('');
  const [sortField, setSortField] = useState<SortField>('contract_cost_php');
  const [sortDesc, setSortDesc] = useState(true);
  const [page, setPage] = useState(0);
  const pageSize = 25;

  useEffect(() => {
    if (!initialFilter) return;
    setRegion(initialFilter.region ?? 'ALL');
    setYear('ALL');
    setAnomaly(initialFilter.anomaly ?? 'all');
    setProvince(initialFilter.province ?? '');
    setContractor('');
    setContractId(initialFilter.contractId ?? '');
    setDescription('');
    setPage(0);
  }, [initialFilter]);

  const activeFilters = useMemo(
    () => ({ region, year, anomaly, province, contractor, contractId, description }),
    [region, year, anomaly, province, contractor, contractId, description]
  );

  const regions = useMemo(
    () => Array.from(new Set(projects.map((p) => p.region_key))).sort(),
    [projects]
  );

  const years = useMemo(
    () =>
      Array.from(
        new Set(projects.map((p) => p.infra_year).filter((y): y is number => y !== null))
      ).sort((a, b) => b - a),
    [projects]
  );

  const provinceOptions = useMemo<ComboboxOption[]>(() => {
    const counts = new Map<string, number>();
    for (const p of projects) {
      if (!p.province_reported) continue;
      if (!matchesBaseFilters(p, activeFilters, 'province')) continue;
      counts.set(p.province_reported, (counts.get(p.province_reported) ?? 0) + 1);
    }
    return Array.from(counts.entries())
      .map(([val, count]) => ({ value: val, label: val, count }))
      .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  }, [projects, activeFilters]);

  const contractorOptions = useMemo<ComboboxOption[]>(() => {
    const counts = new Map<string, number>();
    for (const p of projects) {
      if (!p.contractor_clean) continue;
      if (!matchesBaseFilters(p, activeFilters, 'contractor')) continue;
      counts.set(p.contractor_clean, (counts.get(p.contractor_clean) ?? 0) + 1);
    }
    return Array.from(counts.entries())
      .map(([val, count]) => ({ value: val, label: val, count }))
      .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  }, [projects, activeFilters]);

  const contractIdOptions = useMemo<ComboboxOption[]>(() => {
    const map = new Map<string, { count: number; subtitle: string }>();
    for (const p of projects) {
      if (!p.contract_id) continue;
      if (!matchesBaseFilters(p, activeFilters, 'contractId')) continue;
      const existing = map.get(p.contract_id);
      if (existing) {
        existing.count += 1;
      } else {
        map.set(p.contract_id, {
          count: 1,
          subtitle: `${p.region_key} · ${p.project_description}`,
        });
      }
    }
    return Array.from(map.entries())
      .map(([val, meta]) => ({
        value: val,
        label: val,
        count: meta.count,
        subtitle: meta.subtitle,
      }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [projects, activeFilters]);

  const descriptionOptions = useMemo<ComboboxOption[]>(() => {
    const map = new Map<string, { count: number; subtitle: string }>();
    for (const p of projects) {
      if (!p.project_description) continue;
      if (!matchesBaseFilters(p, activeFilters, 'description')) continue;
      const existing = map.get(p.project_description);
      if (existing) {
        existing.count += 1;
      } else {
        map.set(p.project_description, {
          count: 1,
          subtitle: `${p.contract_id} · ${p.region_key} · ${p.province_reported}`,
        });
      }
    }
    return Array.from(map.entries())
      .map(([val, meta]) => ({
        value: val,
        label: val,
        count: meta.count,
        subtitle: meta.subtitle,
      }))
      .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
  }, [projects, activeFilters]);

  const filtered = useMemo(() => {
    const result = projects.filter((p) => matchesBaseFilters(p, activeFilters));
    result.sort((a, b) => {
      const av = a[sortField] ?? -Infinity;
      const bv = b[sortField] ?? -Infinity;
      return sortDesc ? Number(bv) - Number(av) : Number(av) - Number(bv);
    });
    return result;
  }, [projects, activeFilters, sortField, sortDesc]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const safePage = Math.min(page, totalPages - 1);
  const slice = filtered.slice(safePage * pageSize, (safePage + 1) * pageSize);

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDesc(!sortDesc);
    } else {
      setSortField(field);
      setSortDesc(true);
    }
    setPage(0);
  };

  const resetFilters = () => {
    setRegion('ALL');
    setYear('ALL');
    setAnomaly('all');
    setProvince('');
    setContractor('');
    setContractId('');
    setDescription('');
    setPage(0);
  };

  const activeChips: { key: string; label: string; onRemove: () => void }[] = [];
  if (province) {
    activeChips.push({
      key: 'province',
      label: `Province: ${province}`,
      onRemove: () => {
        setProvince('');
        setPage(0);
      },
    });
  }
  if (contractor) {
    activeChips.push({
      key: 'contractor',
      label: `Contractor: ${contractor}`,
      onRemove: () => {
        setContractor('');
        setPage(0);
      },
    });
  }
  if (contractId) {
    activeChips.push({
      key: 'contractId',
      label: `ContractID: ${contractId}`,
      onRemove: () => {
        setContractId('');
        setPage(0);
      },
    });
  }
  if (description) {
    activeChips.push({
      key: 'description',
      label: `Description: ${description.length > 48 ? `${description.slice(0, 48)}...` : description}`,
      onRemove: () => {
        setDescription('');
        setPage(0);
      },
    });
  }

  return (
    <section aria-labelledby="projects-heading" className="space-y-5">
      <div className="space-y-1">
        <h1
          id="projects-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          Project and anomaly explorer
        </h1>
        <p className="text-sm text-ink-secondary">
          Search all {projects.length.toLocaleString()} completed flood-control projects with live
          match counts on every option, so any filter you pick is guaranteed to return real records.
          Try ContractID <code className="font-mono-tabular">24EE0036</code> to inspect a real
          province-region conflict.
        </p>
      </div>

      <div className="ledger-card p-4 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label htmlFor="region-select" className="block text-xs font-medium text-ink-secondary mb-1">
              Region
            </label>
            <select
              id="region-select"
              value={region}
              onChange={(e) => {
                setRegion(e.target.value);
                setProvince('');
                setPage(0);
              }}
              className="w-full min-h-[44px] px-3 rounded border border-hairline bg-card text-sm text-ink-primary"
            >
              <option value="ALL">All regions ({regions.length})</option>
              {regions.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <SearchableCombobox
            id="province-combobox"
            label={`Province (${provinceOptions.length} available)`}
            placeholder="Select or type a province..."
            value={province}
            options={provinceOptions}
            onChange={(val) => {
              setProvince(val);
              setPage(0);
            }}
          />

          <div>
            <label htmlFor="year-select" className="block text-xs font-medium text-ink-secondary mb-1">
              Infrastructure year
            </label>
            <select
              id="year-select"
              value={year}
              onChange={(e) => {
                setYear(e.target.value);
                setPage(0);
              }}
              className="w-full min-h-[44px] px-3 rounded border border-hairline bg-card text-sm text-ink-primary"
            >
              <option value="ALL">All years</option>
              {years.map((y) => (
                <option key={y} value={String(y)}>
                  {y}
                </option>
              ))}
            </select>
          </div>

          <SearchableCombobox
            id="contract-id-combobox"
            label={`ContractID (${contractIdOptions.length.toLocaleString()} available)`}
            placeholder="Select or type ContractID..."
            value={contractId}
            options={contractIdOptions}
            onChange={(val) => {
              setContractId(val);
              setPage(0);
            }}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
          <SearchableCombobox
            id="contractor-combobox"
            label={`Contractor (${contractorOptions.length.toLocaleString()} available)`}
            placeholder="Select or type a verified contractor..."
            value={contractor}
            options={contractorOptions}
            onChange={(val) => {
              setContractor(val);
              setPage(0);
            }}
          />

          <SearchableCombobox
            id="description-combobox"
            label={`Project description (${descriptionOptions.length.toLocaleString()} available)`}
            placeholder="Select or type project keywords (e.g. Marikina, Revetment)..."
            value={description}
            options={descriptionOptions}
            onChange={(val) => {
              setDescription(val);
              setPage(0);
            }}
          />
        </div>

        {activeChips.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 pt-1">
            {activeChips.map((chip) => (
              <span
                key={chip.key}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-subtle text-ink-primary border border-hairline"
              >
                <span>{chip.label}</span>
                <button
                  type="button"
                  onClick={chip.onRemove}
                  aria-label={`Remove ${chip.label}`}
                  className="text-ink-muted hover:text-ink-primary cursor-pointer font-semibold"
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-hairline">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Anomaly filters">
            {(
              [
                ['all', 'All records'],
                ['psgc', 'PSGC mismatch'],
                ['over_abc', 'Cost > ABC'],
                ['high_value', '>= PHP 100M'],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => {
                  setAnomaly(key);
                  setPage(0);
                }}
                aria-pressed={anomaly === key}
                className={`min-h-[44px] px-3.5 text-xs font-medium rounded border cursor-pointer transition-colors ${
                  anomaly === key
                    ? 'bg-active text-on-active border-active'
                    : 'bg-card text-ink-primary border-hairline hover:bg-subtle'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={resetFilters}
            className="min-h-[44px] px-3.5 text-xs font-medium text-spend hover:underline cursor-pointer"
          >
            Reset filters
          </button>
        </div>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="px-4 py-3 border-b border-hairline flex flex-wrap items-center justify-between gap-2 text-xs text-ink-secondary">
          <span>
            Showing{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {filtered.length === 0 ? 0 : safePage * pageSize + 1}
            </strong>{' '}
            to{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {Math.min((safePage + 1) * pageSize, filtered.length)}
            </strong>{' '}
            of{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {filtered.length.toLocaleString()}
            </strong>{' '}
            projects
          </span>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={safePage === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="min-h-[44px] px-3 rounded border border-hairline bg-card text-ink-primary disabled:opacity-40 cursor-pointer"
            >
              Previous
            </button>
            <span className="font-mono-tabular">
              Page {safePage + 1} / {totalPages}
            </span>
            <button
              type="button"
              disabled={safePage >= totalPages - 1}
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              className="min-h-[44px] px-3 rounded border border-hairline bg-card text-ink-primary disabled:opacity-40 cursor-pointer"
            >
              Next
            </button>
          </div>
        </div>

        {slice.length === 0 ? (
          <div className="p-10 text-center space-y-3">
            <p className="text-sm text-ink-secondary">
              No projects match the current filter combination.
            </p>
            <button
              type="button"
              onClick={resetFilters}
              className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-medium cursor-pointer"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="Filtered flood-control projects table"
          >
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-subtle text-ink-secondary border-b border-hairline sticky top-0">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Contract / Region
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Project description
                  </th>
                  <th
                    scope="col"
                    aria-sort={
                      sortField === 'infra_year' ? (sortDesc ? 'descending' : 'ascending') : 'none'
                    }
                    className="py-2.5 px-4 font-semibold text-right"
                  >
                    <button
                      type="button"
                      onClick={() => toggleSort('infra_year')}
                      className="font-semibold hover:text-ink-primary cursor-pointer"
                    >
                      Year {sortField === 'infra_year' ? (sortDesc ? '↓' : '↑') : ''}
                    </button>
                  </th>
                  <th
                    scope="col"
                    aria-sort={
                      sortField === 'contract_cost_php'
                        ? sortDesc
                          ? 'descending'
                          : 'ascending'
                        : 'none'
                    }
                    className="py-2.5 px-4 font-semibold text-right"
                  >
                    <button
                      type="button"
                      onClick={() => toggleSort('contract_cost_php')}
                      className="font-semibold hover:text-ink-primary cursor-pointer"
                    >
                      Contract cost {sortField === 'contract_cost_php' ? (sortDesc ? '↓' : '↑') : ''}
                    </button>
                  </th>
                  <th
                    scope="col"
                    aria-sort={
                      sortField === 'budget_variance_pct'
                        ? sortDesc
                          ? 'descending'
                          : 'ascending'
                        : 'none'
                    }
                    className="py-2.5 px-4 font-semibold text-right"
                  >
                    <button
                      type="button"
                      onClick={() => toggleSort('budget_variance_pct')}
                      className="font-semibold hover:text-ink-primary cursor-pointer"
                    >
                      Var % {sortField === 'budget_variance_pct' ? (sortDesc ? '↓' : '↑') : ''}
                    </button>
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">
                    Audit flags
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {slice.map((p) => {
                  const overAbc = p.contract_cost_php > p.abc_php;
                  return (
                    <tr key={p.global_id} className="hover:bg-subtle/60 align-top">
                      <td className="py-3 px-4 whitespace-nowrap">
                        <div className="font-mono-tabular font-semibold text-ink-primary">
                          {p.contract_id}
                        </div>
                        <div className="text-xs text-ink-secondary">
                          {p.region_key} · {p.province_reported}
                        </div>
                        {p.has_psgc_region_mismatch && p.psgc_expected_region_key && (
                          <div className="text-[11px] text-warn-ink mt-0.5">
                            PSGC expects {p.psgc_expected_region_key}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 max-w-md">
                        <div className="text-ink-primary">{p.project_description}</div>
                        <div className="text-xs text-ink-muted mt-0.5">{p.contractor_clean}</div>
                      </td>
                      <td className="py-3 px-4 text-right font-mono-tabular text-ink-secondary">
                        {p.infra_year ?? 'N/A'}
                      </td>
                      <td className="py-3 px-4 text-right font-mono-tabular text-ink-primary whitespace-nowrap">
                        {formatPhpCompact(p.contract_cost_php)}
                      </td>
                      <td
                        className={`py-3 px-4 text-right font-mono-tabular whitespace-nowrap ${
                          overAbc ? 'text-danger-ink font-semibold' : 'text-ink-secondary'
                        }`}
                      >
                        {p.budget_variance_pct >= 0 ? '+' : ''}
                        {p.budget_variance_pct.toFixed(2)}%
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex flex-wrap gap-1.5">
                          {p.has_psgc_region_mismatch && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-warn-bg text-warn-ink">
                              PSGC mismatch
                            </span>
                          )}
                          {overAbc && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-danger-bg text-danger-ink">
                              Over ABC
                            </span>
                          )}
                          {!p.has_psgc_region_mismatch && !overAbc && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-ok-bg text-ok-ink">
                              Clean
                            </span>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </article>
    </section>
  );
}
