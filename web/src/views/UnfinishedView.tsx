import { useEffect, useMemo, useState } from 'react';
import type * as echarts from 'echarts';
import { EChartBox } from '../components/EChartBox';
import type { ChartPalette } from '../hooks/useTheme';
import type { UnfinishedData } from '../types';
import { formatPhpCompact } from '../utils/format';

interface Contract {
  contract_id: string;
  status: string;
  region_key: string;
  implementing_office: string;
  contractor: string;
  description: string;
  contract_cost_php: number | null;
  progress_pct: number;
  expiry_date: string | null;
  is_past_original_due_date: boolean;
  is_completed_in_ledger: boolean;
}

const GROUPS = [
  { id: 'past_due', label: 'Past due', keep: (c: Contract) => c.is_past_original_due_date },
  {
    id: 'below_100',
    label: 'Past due, below 100%',
    keep: (c: Contract) => c.is_past_original_due_date && c.progress_pct < 100,
  },
  { id: 'in_ledger', label: 'Completed in the ledger', keep: (c: Contract) => c.is_completed_in_ledger },
  { id: 'all', label: 'All contracts', keep: () => true },
];

const PAGE_SIZE = 25;
const SELECT_CLASS =
  'w-full min-h-[44px] px-3 rounded border border-hairline bg-card text-sm text-ink-primary';
const BUTTON_CLASS =
  'min-h-[44px] px-3 rounded border border-hairline bg-card text-ink-primary disabled:opacity-40 cursor-pointer';

type SummaryRow = UnfinishedData['summary'][number];
type NumberField = Exclude<keyof SummaryRow, 'status' | 'region_key'>;

function total(rows: SummaryRow[], field: NumberField): number {
  return rows.reduce((sum, row) => sum + (row[field] ?? 0), 0);
}

export function UnfinishedView({ chartPalette }: { chartPalette: ChartPalette }) {
  const [data, setData] = useState<UnfinishedData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetch('./data/unfinished.json')
      .then((res) => (res.ok ? (res.json() as Promise<UnfinishedData>) : Promise.reject(new Error(res.statusText))))
      .then((json) => !cancelled && setData(json))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section aria-labelledby="unfinished-heading" className="space-y-6">
      <div className="space-y-1">
        <h1
          id="unfinished-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          Unfinished flood-control contracts
        </h1>
        {data && (
          <p className="text-sm text-ink-secondary max-w-3xl">
            Flood-control contracts that DPWH records do not list as completed, as of{' '}
            {data.reference_date}. They come from a{' '}
            <a
              href={`https://huggingface.co/datasets/${data.source.repository}`}
              target="_blank"
              rel="noopener noreferrer"
              className="text-spend underline underline-offset-2"
            >
              second public source
            </a>{' '}
            and are not part of the ledger on the other pages, so never add the two together.
          </p>
        )}
      </div>

      {failed && (
        <div role="alert" className="ledger-card p-6 border-danger-ink bg-danger-bg text-danger-ink text-sm">
          The list of unfinished contracts could not be loaded. The other pages are not affected. Reload
          the page to try again.
        </div>
      )}
      {!data && !failed && (
        <div role="status" className="ledger-card p-8 text-sm text-ink-secondary">
          Loading unfinished contracts...
        </div>
      )}
      {data && <UnfinishedContracts data={data} chartPalette={chartPalette} />}
    </section>
  );
}

function UnfinishedContracts({ data, chartPalette }: { data: UnfinishedData; chartPalette: ChartPalette }) {
  const contracts = useMemo(
    () => data.rows.map((row) => Object.fromEntries(data.columns.map((name, i) => [name, row[i]])) as unknown as Contract),
    [data]
  );
  const byStatus = (status: string) => data.summary.filter((r) => r.status === status);
  const ongoing = byStatus('On-Going');
  const others = ['For Procurement', 'Terminated', 'Not Yet Started'].map((status) => ({
    status,
    count: total(byStatus(status), 'contract_count'),
  }));

  const chartOption = useMemo<echarts.EChartsOption>(() => {
    const regions = data.summary
      .filter((r) => r.past_due_and_unfinished_count > 0)
      .sort((a, b) => a.past_due_and_unfinished_count - b.past_due_and_unfinished_count);
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: chartPalette.surfaceCard,
        borderColor: chartPalette.borderHairline,
        textStyle: { color: chartPalette.inkPrimary, fontFamily: 'JetBrains Mono, monospace', fontSize: 12 },
      },
      grid: { left: 16, right: 48, top: 8, bottom: 38, containLabel: true },
      xAxis: {
        type: 'value',
        name: 'Contracts',
        nameLocation: 'middle',
        nameGap: 24,
        nameTextStyle: { color: chartPalette.inkSecondary, fontSize: 11 },
        axisLabel: { color: chartPalette.inkSecondary, fontFamily: 'JetBrains Mono, monospace', fontSize: 11 },
        splitLine: { lineStyle: { color: chartPalette.borderHairline, type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: regions.map((r) => r.region_key),
        axisLabel: { color: chartPalette.inkPrimary, fontSize: 11, interval: 0 },
      },
      series: [
        {
          name: 'Past due, below 100%',
          type: 'bar',
          barMaxWidth: 16,
          data: regions.map((r) => r.past_due_and_unfinished_count),
          itemStyle: { color: chartPalette.signalWarnInk, borderRadius: [0, 3, 3, 0] },
          label: {
            show: true,
            position: 'right',
            color: chartPalette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
        },
      ],
    };
  }, [data, chartPalette]);

  return (
    <>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="ledger-card p-5 space-y-3">
          <div>
            <div className="text-xs font-medium text-ink-secondary">Not completed</div>
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ink-primary">
              {total(ongoing, 'contract_count').toLocaleString()} ongoing
            </div>
            <div className="text-xs text-ink-secondary mt-1">
              Worth {formatPhpCompact(total(ongoing, 'contract_cost_php'))} in contract cost
            </div>
          </div>
          <dl className="pt-3 border-t border-hairline text-xs space-y-1">
            {others.map(({ status, count }) => (
              <div key={status} className="flex justify-between gap-2">
                <dt className="text-ink-secondary">{status}</dt>
                <dd className="font-mono-tabular text-ink-primary">{count.toLocaleString()}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div
          role="group"
          aria-label="Past the original due date"
          className="ledger-card p-5 lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-5"
        >
          <div>
            <div className="text-xs font-medium text-ink-secondary">
              Ongoing and past the original due date on {data.reference_date}
            </div>
            <div className="font-mono-tabular text-2xl font-semibold mt-1 text-warn-ink">
              {total(ongoing, 'past_original_due_date_count').toLocaleString()}
            </div>
            <p className="text-xs text-ink-secondary mt-1">
              <strong className="font-mono-tabular text-ink-primary">
                {total(ongoing, 'past_due_and_unfinished_count').toLocaleString()}
              </strong>{' '}
              report less than 100% progress, worth{' '}
              {formatPhpCompact(total(ongoing, 'past_due_and_unfinished_cost_php'))}. The other{' '}
              <strong className="font-mono-tabular text-ink-primary">
                {total(ongoing, 'reported_complete_count').toLocaleString()}
              </strong>{' '}
              report 100%, so the work may be done and only the paperwork open.
            </p>
          </div>
          <div className="text-xs text-ink-secondary space-y-1.5">
            <div className="font-semibold text-ink-primary">What this count cannot tell you</div>
            <ul className="list-disc pl-4 space-y-1.5">
              <li>
                Who is at fault. Approved extensions and suspensions are not in the source, so a contract
                can be past its original date with permission.
              </li>
              <li>What has happened since. The records describe {data.reference_date}, not today.</li>
            </ul>
          </div>
        </div>
      </div>

      <article className="ledger-card p-5">
        <h2 className="text-sm font-semibold text-ink-primary">
          Past the original due date and below 100% progress, by region
        </h2>
        <p className="text-xs text-ink-secondary mt-0.5 mb-3">
          Counts, not rates: regions with more contracts also have more of these.
        </p>
        <EChartBox
          option={chartOption}
          height={440}
          ariaLabel="Horizontal bar chart of ongoing contracts past their original due date and below 100% progress, by region"
        />
      </article>

      <ContractList contracts={contracts} />
    </>
  );
}

function ContractList({ contracts }: { contracts: Contract[] }) {
  const [group, setGroup] = useState(GROUPS[0].id);
  const [status, setStatus] = useState('');
  const [region, setRegion] = useState('');
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<'due' | 'cost'>('due');
  const [page, setPage] = useState(0);

  const regions = useMemo(() => [...new Set(contracts.map((c) => c.region_key))].sort(), [contracts]);
  const statuses = useMemo(() => [...new Set(contracts.map((c) => c.status))].sort(), [contracts]);

  const filtered = useMemo(() => {
    const keep = GROUPS.find((g) => g.id === group)?.keep ?? (() => true);
    const words = search.trim().toLowerCase();
    return contracts
      .filter(
        (c) =>
          keep(c) &&
          (!status || c.status === status) &&
          (!region || c.region_key === region) &&
          (!words ||
            `${c.contract_id} ${c.contractor} ${c.implementing_office} ${c.description}`.toLowerCase().includes(words))
      )
      .sort((a, b) =>
        sort === 'due'
          ? (a.expiry_date ?? '9999').localeCompare(b.expiry_date ?? '9999')
          : (b.contract_cost_php ?? 0) - (a.contract_cost_php ?? 0)
      );
  }, [contracts, group, status, region, search, sort]);

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const visible = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  const change = <T,>(set: (value: T) => void) => (value: T) => {
    set(value);
    setPage(0);
  };
  const reset = () => {
    setGroup(GROUPS[0].id);
    setStatus('');
    setRegion('');
    setSearch('');
    setPage(0);
  };

  return (
    <>
      <div className="ledger-card p-4 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <label className="block text-xs font-medium text-ink-secondary space-y-1">
            <span>Search contract ID, contractor, office, or description</span>
            <input
              type="search"
              value={search}
              onChange={(e) => change(setSearch)(e.target.value)}
              className={SELECT_CLASS}
            />
          </label>
          <label className="block text-xs font-medium text-ink-secondary space-y-1">
            <span>Status</span>
            <select value={status} onChange={(e) => change(setStatus)(e.target.value)} className={SELECT_CLASS}>
              <option value="">All statuses</option>
              {statuses.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label className="block text-xs font-medium text-ink-secondary space-y-1">
            <span>Region</span>
            <select value={region} onChange={(e) => change(setRegion)(e.target.value)} className={SELECT_CLASS}>
              <option value="">All regions</option>
              {regions.map((r) => (
                <option key={r}>{r}</option>
              ))}
            </select>
          </label>
          <label className="block text-xs font-medium text-ink-secondary space-y-1">
            <span>Sort by</span>
            <select
              value={sort}
              onChange={(e) => change(setSort)(e.target.value as 'due' | 'cost')}
              className={SELECT_CLASS}
            >
              <option value="due">Oldest due date</option>
              <option value="cost">Highest contract cost</option>
            </select>
          </label>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-hairline">
          <div role="group" aria-label="Contract groups" className="flex flex-wrap gap-2">
            {GROUPS.map((g) => (
              <button
                key={g.id}
                type="button"
                aria-pressed={group === g.id}
                onClick={() => change(setGroup)(g.id)}
                className={`min-h-[44px] px-3.5 text-xs font-medium rounded border cursor-pointer ${
                  group === g.id
                    ? 'bg-active text-on-active border-active'
                    : 'bg-card text-ink-primary border-hairline hover:bg-subtle'
                }`}
              >
                {g.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            onClick={reset}
            className="min-h-[44px] px-3.5 text-xs font-medium text-spend hover:underline cursor-pointer"
          >
            Reset filters
          </button>
        </div>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="px-4 py-3 border-b border-hairline flex flex-wrap items-center justify-between gap-2 text-xs text-ink-secondary">
          <span aria-live="polite">
            {`Showing ${filtered.length === 0 ? 0 : page * PAGE_SIZE + 1} to ${Math.min((page + 1) * PAGE_SIZE, filtered.length)} of ${filtered.length.toLocaleString()} contracts`}
          </span>
          <div className="flex items-center gap-2">
            <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)} className={BUTTON_CLASS}>
              Previous
            </button>
            <span className="font-mono-tabular">
              Page {page + 1} / {pages}
            </span>
            <button type="button" disabled={page >= pages - 1} onClick={() => setPage(page + 1)} className={BUTTON_CLASS}>
              Next
            </button>
          </div>
        </div>
        {visible.length === 0 ? (
          <p className="p-10 text-center text-sm text-ink-secondary">No contracts match these filters.</p>
        ) : (
          <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Unfinished contracts table">
            <table className="w-full text-left border-collapse text-[13px]">
              <thead className="bg-subtle text-ink-secondary border-b border-hairline">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Contract / Region</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Description</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Status</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold text-right">Progress</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold">Original due date</th>
                  <th scope="col" className="py-2.5 px-4 font-semibold text-right">Contract cost</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-hairline">
                {visible.map((c) => (
                  <tr key={c.contract_id} className="align-top">
                    <td className="py-3 px-4 whitespace-nowrap">
                      <div className="font-mono-tabular font-semibold text-ink-primary">{c.contract_id}</div>
                      <div className="text-xs text-ink-secondary">
                        {c.region_key === c.implementing_office ? c.region_key : `${c.region_key} · ${c.implementing_office}`}
                      </div>
                    </td>
                    <td className="py-3 px-4 min-w-64 max-w-md">
                      <div className="text-ink-primary">{c.description}</div>
                      <div className="text-xs text-ink-secondary mt-0.5">{c.contractor}</div>
                    </td>
                    <td className="py-3 px-4">
                      <div className="text-ink-primary whitespace-nowrap">{c.status}</div>
                      {c.is_completed_in_ledger && (
                        <div className="text-xs text-warn-ink mt-0.5">Completed in the ledger</div>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right font-mono-tabular text-ink-primary">{c.progress_pct}%</td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <div className="font-mono-tabular text-ink-primary">{c.expiry_date ?? 'Not set'}</div>
                      {c.is_past_original_due_date && <div className="text-xs text-warn-ink mt-0.5">Past due</div>}
                    </td>
                    <td className="py-3 px-4 text-right font-mono-tabular text-ink-primary whitespace-nowrap">
                      {c.contract_cost_php === null ? 'Unknown' : formatPhpCompact(c.contract_cost_php)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>
    </>
  );
}
