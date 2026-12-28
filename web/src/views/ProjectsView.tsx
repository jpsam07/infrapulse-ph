import { useMemo, useState } from 'react';
import type { ProjectRecord } from '../types';
import { formatPhpCompact } from '../utils/format';

interface ProjectsViewProps {
  projects: ProjectRecord[];
}

type AnomalyFilter = 'all' | 'psgc' | 'over_abc' | 'high_value';
type SortField = 'contract_cost_php' | 'budget_variance_pct' | 'infra_year';

export function ProjectsView({ projects }: ProjectsViewProps) {
  const [query, setQuery] = useState('');
  const [region, setRegion] = useState('ALL');
  const [year, setYear] = useState('ALL');
  const [anomaly, setAnomaly] = useState<AnomalyFilter>('all');
  const [sortField, setSortField] = useState<SortField>('contract_cost_php');
  const [sortDesc, setSortDesc] = useState(true);
  const [page, setPage] = useState(0);
  const pageSize = 25;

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

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const result = projects.filter((p) => {
      if (region !== 'ALL' && p.region_key !== region) return false;
      if (year !== 'ALL' && String(p.infra_year) !== year) return false;
      if (anomaly === 'psgc' && !p.has_psgc_region_mismatch) return false;
      if (anomaly === 'over_abc' && p.contract_cost_php <= p.abc_php) return false;
      if (anomaly === 'high_value' && p.contract_cost_php < 100_000_000) return false;
      if (q) {
        const hay = `${p.contract_id} ${p.project_description} ${p.contractor_clean} ${p.province_reported}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    result.sort((a, b) => {
      const av = a[sortField] ?? -Infinity;
      const bv = b[sortField] ?? -Infinity;
      return sortDesc ? Number(bv) - Number(av) : Number(av) - Number(bv);
    });
    return result;
  }, [projects, query, region, year, anomaly, sortField, sortDesc]);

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
    setQuery('');
    setRegion('ALL');
    setYear('ALL');
    setAnomaly('all');
    setPage(0);
  };

  return (
    <section aria-labelledby="projects-heading" className="space-y-5">
      <div className="space-y-1">
        <h1 id="projects-heading" className="font-editorial text-2xl sm:text-3xl font-semibold text-[#14171A]">
          Project and anomaly explorer
        </h1>
        <p className="text-sm text-[#4F565E]">
          Instant client-side search and filtering across all {projects.length.toLocaleString()} validated Silver flood-control records.
        </p>
      </div>

      <div className="ledger-card p-4 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2">
            <label htmlFor="project-search" className="block text-xs font-medium text-[#4F565E] mb-1">
              Search description, ContractID, contractor, or province
            </label>
            <input
              id="project-search"
              type="search"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setPage(0);
              }}
              placeholder="Example: Marikina, 24EE0036, Revetment..."
              className="w-full min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white text-sm text-[#14171A]"
            />
          </div>

          <div>
            <label htmlFor="region-select" className="block text-xs font-medium text-[#4F565E] mb-1">
              Region
            </label>
            <select
              id="region-select"
              value={region}
              onChange={(e) => {
                setRegion(e.target.value);
                setPage(0);
              }}
              className="w-full min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white text-sm text-[#14171A]"
            >
              <option value="ALL">All regions</option>
              {regions.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="year-select" className="block text-xs font-medium text-[#4F565E] mb-1">
              Infrastructure year
            </label>
            <select
              id="year-select"
              value={year}
              onChange={(e) => {
                setYear(e.target.value);
                setPage(0);
              }}
              className="w-full min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white text-sm text-[#14171A]"
            >
              <option value="ALL">All years</option>
              {years.map((y) => (
                <option key={y} value={String(y)}>
                  {y}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 border-t border-[#E4E2DC]">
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
                className={`min-h-[44px] px-3.5 text-xs font-medium rounded border cursor-pointer ${
                  anomaly === key
                    ? 'bg-[#14171A] text-white border-[#14171A]'
                    : 'bg-white text-[#14171A] border-[#E4E2DC] hover:bg-[#F2F0EC]'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={resetFilters}
            className="min-h-[44px] px-3.5 text-xs font-medium text-[#1B5E9E] hover:underline cursor-pointer"
          >
            Reset filters
          </button>
        </div>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="px-4 py-3 border-b border-[#E4E2DC] flex flex-wrap items-center justify-between gap-2 text-xs text-[#4F565E]">
          <span>
            Showing{' '}
            <strong className="font-mono-tabular text-[#14171A]">
              {filtered.length === 0 ? 0 : safePage * pageSize + 1}
            </strong>{' '}
            to{' '}
            <strong className="font-mono-tabular text-[#14171A]">
              {Math.min((safePage + 1) * pageSize, filtered.length)}
            </strong>{' '}
            of{' '}
            <strong className="font-mono-tabular text-[#14171A]">
              {filtered.length.toLocaleString()}
            </strong>{' '}
            projects
          </span>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={safePage === 0}
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              className="min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white disabled:opacity-40 cursor-pointer"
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
              className="min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white disabled:opacity-40 cursor-pointer"
            >
              Next
            </button>
          </div>
        </div>

        {slice.length === 0 ? (
          <div className="p-10 text-center space-y-3">
            <p className="text-sm text-[#4F565E]">No projects match the current filter combination.</p>
            <button
              type="button"
              onClick={resetFilters}
              className="min-h-[44px] px-4 rounded bg-[#14171A] text-white text-xs font-medium cursor-pointer"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC] sticky top-0">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Contract / Region</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Project description</th>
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
                      className="font-semibold hover:text-[#14171A] cursor-pointer"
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
                      className="font-semibold hover:text-[#14171A] cursor-pointer"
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
                      className="font-semibold hover:text-[#14171A] cursor-pointer"
                    >
                      Var % {sortField === 'budget_variance_pct' ? (sortDesc ? '↓' : '↑') : ''}
                    </button>
                  </th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Audit flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E4E2DC]">
                {slice.map((p) => {
                  const overAbc = p.contract_cost_php > p.abc_php;
                  return (
                    <tr key={p.global_id} className="hover:bg-[#F8F7F4] align-top">
                      <td className="py-3 px-4 whitespace-nowrap">
                        <div className="font-mono-tabular font-semibold text-[#14171A]">
                          {p.contract_id}
                        </div>
                        <div className="text-xs text-[#4F565E]">
                          {p.region_key} · {p.province_reported}
                        </div>
                        {p.has_psgc_region_mismatch && p.psgc_expected_region_key && (
                          <div className="text-[11px] text-[#92400E] mt-0.5">
                            PSGC expects {p.psgc_expected_region_key}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4 max-w-md">
                        <div className="text-[#14171A]">{p.project_description}</div>
                        <div className="text-xs text-[#697077] mt-0.5">{p.contractor_clean}</div>
                      </td>
                      <td className="py-3 px-4 text-right font-mono-tabular text-[#4F565E]">
                        {p.infra_year ?? 'N/A'}
                      </td>
                      <td className="py-3 px-4 text-right font-mono-tabular text-[#14171A] whitespace-nowrap">
                        {formatPhpCompact(p.contract_cost_php)}
                      </td>
                      <td
                        className={`py-3 px-4 text-right font-mono-tabular whitespace-nowrap ${
                          overAbc ? 'text-[#991B1B] font-semibold' : 'text-[#4F565E]'
                        }`}
                      >
                        {p.budget_variance_pct >= 0 ? '+' : ''}
                        {p.budget_variance_pct.toFixed(2)}%
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex flex-wrap gap-1.5">
                          {p.has_psgc_region_mismatch && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#FEF3C7] text-[#92400E]">
                              PSGC mismatch
                            </span>
                          )}
                          {overAbc && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#FEE2E2] text-[#991B1B]">
                              Over ABC
                            </span>
                          )}
                          {!p.has_psgc_region_mismatch && !overAbc && (
                            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#E6F4EA] text-[#1E603A]">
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
