import { useEffect, useMemo, useRef, useState } from 'react';
import { EChartBox } from '../components/EChartBox';
import { TermExplainer } from '../components/TermExplainer';
import { NOTEBOOK_URL } from '../config/links';
import type { ChartPalette } from '../hooks/useTheme';
import type {
  ActiveTab,
  EdaReport,
  EvalReport,
  ProjectDeepLinkFilter,
  SummaryData,
} from '../types';
import { formatMonth, formatPhpCompact, formatPlace } from '../utils/format';
import { rainfallByHub } from '../utils/rainfall';
import {
  barmmMismatchCount,
  buildStoryChart,
  regionIvbMismatchCount,
  type ChapterId,
} from './storyCharts';

/** Edit date of the source data behind the one example that is written by hand (23FA0034). */
const EXAMPLE_SOURCE_DATE = '2025-08-04';

const BRONZE_COLUMN_LABELS: Record<string, string> = {
  municipality: 'municipality',
  completion_date_original_raw: 'original target completion date',
};

interface StoryViewProps {
  eda: EdaReport;
  summary: SummaryData;
  evalReport: EvalReport;
  chartPalette: ChartPalette;
  onNavigate: (tab: ActiveTab, projectPreset?: ProjectDeepLinkFilter) => void;
}

interface ChapterNavItem {
  id: ChapterId;
  shortLabel: string;
  number: number;
}

const CHAPTER_ITEMS: ChapterNavItem[] = [
  { id: 'ch1', shortLabel: '1. Ledger coverage', number: 1 },
  { id: 'ch2', shortLabel: '2. Spreadsheet breaks', number: 2 },
  { id: 'ch3', shortLabel: '3. Money and ABC', number: 3 },
  { id: 'ch4', shortLabel: '4. Schedule clock', number: 4 },
  { id: 'ch5', shortLabel: '5. Local HHI', number: 5 },
  { id: 'ch6', shortLabel: '6. Rain and AI triage', number: 6 },
];

const SUB_VIEW_OPTIONS: Partial<Record<ChapterId, { id: string; label: string }[]>> = {
  ch2: [
    { id: 'dates', label: '3 date formats' },
    { id: 'psgc', label: 'PSGC mismatches' },
    { id: 'fanout', label: 'Join fan-out' },
  ],
  ch3: [
    { id: 'cost', label: 'Cost brackets' },
    { id: 'abc', label: 'ABC variance' },
  ],
  ch5: [
    { id: 'hhi', label: 'Local province HHI' },
    { id: 'jv', label: 'Joint Venture vs Solo' },
  ],
  ch6: [
    { id: 'triage', label: 'Full-ledger AI triage' },
    { id: 'rain', label: '8-hub Rain vs Spend' },
  ],
};

function useIsDesktop(): boolean {
  const [isDesktop, setIsDesktop] = useState<boolean>(() => {
    if (typeof window === 'undefined') return true;
    return window.matchMedia('(min-width: 1024px)').matches;
  });

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const mq = window.matchMedia('(min-width: 1024px)');
    const onChange = (event: MediaQueryListEvent) => setIsDesktop(event.matches);
    setIsDesktop(mq.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  return isDesktop;
}

export function StoryView({
  eda,
  summary,
  evalReport,
  chartPalette,
  onNavigate,
}: StoryViewProps) {
  const isDesktop = useIsDesktop();
  const [activeChapter, setActiveChapter] = useState<ChapterId>('ch1');
  const [revealed, setRevealed] = useState<Record<ChapterId, boolean>>({
    ch1: true,
    ch2: false,
    ch3: false,
    ch4: false,
    ch5: false,
    ch6: false,
  });
  const [subViews, setSubViews] = useState<Record<ChapterId, string>>({
    ch1: 'coverage',
    ch2: 'dates',
    ch3: 'cost',
    ch4: 'schedule',
    ch5: 'hhi',
    ch6: 'triage',
  });

  const chapterRefs = useRef<Record<ChapterId, HTMLElement | null>>({
    ch1: null,
    ch2: null,
    ch3: null,
    ch4: null,
    ch5: null,
    ch6: null,
  });

  useEffect(() => {
    if (typeof IntersectionObserver === 'undefined') return;

    const observer = new IntersectionObserver(
      (entries) => {
        let bestId: ChapterId | null = null;
        let bestRatio = 0;

        for (const entry of entries) {
          const id = entry.target.getAttribute('data-chapter-id') as ChapterId | null;
          if (!id) continue;
          if (entry.isIntersecting) {
            setRevealed((prev) => (prev[id] ? prev : { ...prev, [id]: true }));
            if (entry.intersectionRatio >= bestRatio) {
              bestRatio = entry.intersectionRatio;
              bestId = id;
            }
          }
        }

        if (bestId) {
          setActiveChapter(bestId);
        }
      },
      {
        rootMargin: '-20% 0px -45% 0px',
        threshold: [0.15, 0.35, 0.6],
      }
    );

    for (const item of CHAPTER_ITEMS) {
      const node = chapterRefs.current[item.id];
      if (node) observer.observe(node);
    }

    return () => observer.disconnect();
  }, []);

  const jumpToChapter = (id: ChapterId) => {
    setActiveChapter(id);
    setRevealed((prev) => (prev[id] ? prev : { ...prev, [id]: true }));
    const node = chapterRefs.current[id];
    if (!node) return;
    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    node.scrollIntoView({
      behavior: prefersReduced ? 'auto' : 'smooth',
      block: 'start',
    });
  };

  const setChapterSubView = (chapter: ChapterId, viewId: string) => {
    setSubViews((prev) => ({ ...prev, [chapter]: viewId }));
  };

  const stickyChart = useMemo(
    () => buildStoryChart(activeChapter, subViews[activeChapter], eda, summary, chartPalette),
    [activeChapter, subViews, eda, summary, chartPalette]
  );

  const traceById = useMemo(() => {
    const map = new Map<string, EdaReport['trace_contracts'][number]>();
    for (const c of eda.trace_contracts) {
      map.set(c.contract_id, c);
    }
    return map;
  }, [eda.trace_contracts]);

  const coreYears = useMemo(
    () => eda.coverage.by_year.filter((y) => y.infra_year >= 2022 && y.infra_year <= 2024),
    [eda.coverage.by_year]
  );
  const coreYearsCount = coreYears.reduce((acc, row) => acc + row.project_count, 0);
  const coreYearsShare =
    eda.inventory.silver_rows > 0 ? (100 * coreYearsCount) / eda.inventory.silver_rows : 0;

  const overAbcAboveOne =
    eda.budget_variance.buckets.find((b) => b.label === 'Over ABC (> +1%)') ?? null;
  const overAbcMidCount =
    eda.budget_variance.over_abc_total_count -
    eda.budget_variance.over_abc_rounding_only_count -
    (overAbcAboveOne?.count ?? 0);

  const peak25to50 = eda.cost_distribution.buckets.find((b) => b.label === '25M-50M');
  const peak75to100 = eda.cost_distribution.buckets.find((b) => b.label === '75M-100M');
  const share75to100 = (
    (100 * (peak75to100?.spend_php_b ?? 0)) /
    eda.cost_distribution.total_spend_php_b
  ).toFixed(0);
  const late1to30 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (2-30d)');
  const late31to180 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (31-180d)');
  const lateOver180 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (> 180d)');
  const earlyOver30 = eda.schedule_variance.buckets.find((b) => b.label === 'Early (> 30d)');

  const jvRow = eda.joint_ventures.find((r) => r.is_joint_venture);
  const soloRow = eda.joint_ventures.find((r) => !r.is_joint_venture);
  const jvMedianGapPct =
    jvRow && soloRow ? 100 * (jvRow.median_cost_php_m / soloRow.median_cost_php_m - 1) : null;
  const highHhi = eda.local_hhi_top_provinces.filter((p) => p.local_hhi >= 2500);
  const highHhiCount = highHhi.length;
  const highHhiTopShares = highHhi.map((p) => p.top_contractor_share_pct);
  const largestModerateHhi = eda.local_hhi_top_provinces
    .filter((p) => p.local_hhi >= 1500 && p.local_hhi < 2500)
    .sort((a, b) => b.spend_php_b - a.spend_php_b)
    .slice(0, 2);
  const inspectProvinces = [largestModerateHhi[0], highHhi[0]].filter((p) => p !== undefined);
  const windowStart = formatMonth(eda.coverage.completion_window_start);
  const windowEnd = formatMonth(eda.coverage.completion_window_end);
  const spendByYear = (year: number) =>
    (eda.coverage.by_year.find((y) => y.infra_year === year)?.spend_php_b ?? 0).toFixed(2);
  const missingTowns = eda.inventory.bronze_missing_columns.find((c) => c.column === 'municipality');
  const dateFormats = (column: string) =>
    eda.inventory.date_format_mix.find((d) => d.column === column);
  const mostOverAbc = eda.budget_variance.highest_examples
    .filter((c) => c.budget_variance_pct > 0)
    .slice(0, 2);
  const longestDelay = eda.schedule_variance.most_delayed_examples[0];
  const hubs = rainfallByHub(summary.rainfall_vs_spend);
  const hubText = (hub: (typeof hubs)[number]) =>
    `${hub.region}, ${Math.round(hub.averageMm).toLocaleString()} mm/yr`;
  const topSpendHub = [...hubs].sort((a, b) => b.spendPhp - a.spendPhp)[0];
  const unclearTitles = eda.full_ledger_triage.classes.find(
    (c) => c.predicted_class === 'multi_scope_unclear'
  );
  const triggerCount = (name: string) =>
    (eda.full_ledger_triage.triggers.find((t) => t.trigger.startsWith(name))?.count ?? 0).toLocaleString();
  const topSharedCoord = eda.coordinates.top_shared_points[0];
  const trace24EE0036 = traceById.get('24EE0036');

  const activeChapterMeta =
    CHAPTER_ITEMS.find((item) => item.id === activeChapter) ?? CHAPTER_ITEMS[0];

  const activeReceipts = useMemo(() => {
    switch (activeChapter) {
      case 'ch1':
        return [
          { label: 'Completed projects', value: eda.inventory.silver_rows.toLocaleString() },
          { label: 'Total spend', value: `PHP ${eda.cost_distribution.total_spend_php_b.toFixed(2)}B` },
          { label: '2022-2024 share', value: `${coreYearsShare.toFixed(1)}%` },
        ];
      case 'ch2':
        return [
          { label: 'Mixed date columns', value: '3 formats' },
          { label: 'PSGC mismatches', value: String(summary.totals.psgc_mismatch_count) },
          {
            label: 'Naive join fan-out',
            value: eda.fanout_proof ? `${eda.fanout_proof.inflation_multiplier}x` : 'N/A',
          },
        ];
      case 'ch3':
        return [
          { label: 'Median cost', value: `PHP ${eda.cost_distribution.median_php_m.toFixed(2)}M` },
          { label: 'IQR spread', value: `PHP ${eda.cost_distribution.iqr_php_m.toFixed(2)}M` },
          { label: 'Over ABC (> +1%)', value: String(overAbcAboveOne?.count ?? 0) },
        ];
      case 'ch4':
        return [
          { label: 'Over 30 days late', value: `${eda.schedule_variance.over_30d_pct.toFixed(2)}%` },
          { label: 'Median vs mean', value: `+${eda.schedule_variance.median_days}d / ${eda.schedule_variance.mean_days}d` },
          { label: 'Max delay', value: `+${eda.schedule_variance.max_days?.toLocaleString() ?? 0}d` },
        ];
      case 'ch5':
        return [
          { label: 'National HHI', value: eda.national_hhi.toFixed(2) },
          { label: 'Provinces >= 2,500', value: String(highHhiCount) },
          {
            label: 'JV vs Solo median',
            value: `${jvRow?.median_cost_php_m.toFixed(1) ?? '0'}M / ${soloRow?.median_cost_php_m.toFixed(1) ?? '0'}M`,
          },
        ];
      case 'ch6':
        return [
          { label: 'Rule agreement F1', value: evalReport.macro_f1.toFixed(4) },
          { label: 'Full-ledger escalated', value: `${eda.full_ledger_triage.escalated_pct.toFixed(2)}%` },
          { label: 'Auto-approved', value: eda.full_ledger_triage.auto_approved_count.toLocaleString() },
        ];
    }
  }, [
    activeChapter,
    coreYearsShare,
    eda,
    evalReport.macro_f1,
    highHhiCount,
    jvRow,
    overAbcAboveOne,
    soloRow,
    summary.totals.psgc_mismatch_count,
  ]);

  const renderSubViewToggle = (chapter: ChapterId) => {
    const options = SUB_VIEW_OPTIONS[chapter];
    if (!options) return null;
    return (
      <div
        role="group"
        aria-label={`Chart view options for chapter ${chapter.slice(2)}`}
        className="flex flex-wrap gap-1.5"
      >
        {options.map((opt) => {
          const selected = subViews[chapter] === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              aria-pressed={selected}
              onClick={() => setChapterSubView(chapter, opt.id)}
              className={`min-h-[44px] px-3 text-xs font-medium rounded border cursor-pointer ${
                selected
                  ? 'bg-active text-on-active border-active'
                  : 'bg-card text-ink-primary border-hairline hover:bg-subtle'
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>
    );
  };

  const renderMobileInlineChart = (chapter: ChapterId) => {
    if (isDesktop) return null;
    const spec = buildStoryChart(chapter, subViews[chapter], eda, summary, chartPalette);
    return (
      <div className="mt-4 pt-4 border-t border-hairline space-y-3">
        <div className="space-y-1">
          <h3 className="text-sm font-semibold text-ink-primary">{spec.title}</h3>
          <p className="text-xs text-ink-secondary">{spec.subtitle}</p>
        </div>
        {renderSubViewToggle(chapter)}
        <EChartBox option={spec.option} height={290} ariaLabel={spec.ariaLabel} />
      </div>
    );
  };

  return (
    <section aria-labelledby="story-heading" className="space-y-6">
      <div className="ledger-card p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5 max-w-3xl">
            <div className="text-xs font-semibold uppercase tracking-wider text-spend">
              Six-chapter public audit walkthrough
            </div>
            <h1
              id="story-heading"
              className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
            >
              {share75to100}% of flood-control spending went to projects costing PHP 75M to 100M
            </h1>
            <p className="text-sm text-ink-secondary">
              A plain-English tour of{' '}
              <strong className="font-mono-tabular text-ink-primary">
                {eda.inventory.silver_rows.toLocaleString()}
              </strong>{' '}
              public DPWH projects worth{' '}
              <strong className="font-mono-tabular text-ink-primary">
                PHP {eda.cost_distribution.total_spend_php_b.toFixed(2)}B
              </strong>{' '}
              (funded {eda.inventory.min_year} to {eda.inventory.max_year}, completed {windowStart} to{' '}
              {windowEnd}). Every chart, receipt, and caveat reads directly from the tested DuckDB tables.
            </p>
          </div>

          <a
            href={NOTEBOOK_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[44px] px-4 inline-flex items-center rounded border border-hairline bg-subtle text-xs font-semibold text-ink-primary hover:bg-canvas transition-colors"
          >
            Open interactive Marimo notebook
          </a>
        </div>

        <nav
          aria-label="Story chapters"
          className="flex flex-wrap gap-1.5 pt-3 border-t border-hairline"
        >
          {CHAPTER_ITEMS.map((item) => {
            const isActive = activeChapter === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={isActive}
                onClick={() => jumpToChapter(item.id)}
                className={`min-h-[44px] px-3 text-xs font-medium rounded border cursor-pointer ${
                  isActive
                    ? 'bg-active text-on-active border-active'
                    : 'bg-card text-ink-secondary border-hairline hover:bg-subtle hover:text-ink-primary'
                }`}
              >
                {item.shortLabel}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-6 space-y-6">
          {/* Chapter 1 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch1 = el;
            }}
            data-chapter-id="ch1"
            data-revealed={revealed.ch1 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch1')}
            aria-labelledby="ch1-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch1' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 1 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-subtle text-ink-secondary">
                Coverage check
              </span>
            </div>

            <h2 id="ch1-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              PHP {eda.cost_distribution.total_spend_php_b.toFixed(2)}B in finished projects, seen
              through a three-year window
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Public DPWH records list{' '}
              <span className="font-mono-tabular">
                {eda.inventory.silver_rows.toLocaleString()}
              </span>{' '}
              flood-control projects under{' '}
              <span className="font-mono-tabular">
                {eda.inventory.unique_contract_ids.toLocaleString()}
              </span>{' '}
              contracts and{' '}
              <span className="font-mono-tabular">
                {eda.inventory.unique_contractors.toLocaleString()}
              </span>{' '}
              contractor names. Every one was completed between{' '}
              {eda.coverage.completion_window_start} and {eda.coverage.completion_window_end}.
            </p>

            <p className="text-sm text-ink-secondary">
              That window explains why{' '}
              <span className="font-mono-tabular">{coreYearsShare.toFixed(1)}%</span> of projects (
              <span className="font-mono-tabular">{coreYearsCount.toLocaleString()}</span>) belong to
              2022 to 2024. Work funded in 2018 to 2021 appears only if it finished after the window
              opened, so on-time projects from those years are mostly missing. Work funded in 2024
              and 2025 appears only if it finished before the window closed. A line from 2023 (PHP{' '}
              {spendByYear(2023)}B) down to 2025 (PHP {spendByYear(2025)}B) would show the window closing, not a budget cut.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
              <TermExplainer
                label="Coverage bias"
                term="Coverage bias"
                explanation="Skew caused when a dataset leaves out part of what it seems to cover. This source lists only projects completed inside a fixed window, so early and recent years are incomplete."
              />
              <TermExplainer
                label="Saved data snapshot"
                term="Saved data snapshot"
                explanation="Pre-computed JSON files exported from DuckDB Gold models so the browser loads verified metrics in milliseconds with zero paid backend servers."
              />
            </div>

            {renderMobileInlineChart('ch1')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              Yearly totals here are not budgets, and unfinished, stalled, or terminated projects do
              not appear at all.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('overview')}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Explore Overview ledger
              </button>
            </div>
          </article>

          {/* Chapter 2 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch2 = el;
            }}
            data-chapter-id="ch2"
            data-revealed={revealed.ch2 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch2')}
            aria-labelledby="ch2-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch2' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 2 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-warn-bg text-warn-ink">
                {eda.inventory.dq_findings_rows.toLocaleString()} audit findings
              </span>
            </div>

            <h2 id="ch2-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Four concrete ways raw public spreadsheets break naive math
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Every complete row mixes three incompatible date formats,{' '}
              {(missingTowns?.missing_count ?? 0).toLocaleString()} rows (
              {(missingTowns?.missing_pct ?? 0).toFixed(2)}%) omit a municipality, and{' '}
              {summary.totals.psgc_mismatch_count} rows list impossible province-region pairs.
              {eda.fanout_proof &&
                ` A naive join to daily rainfall inflates ${eda.fanout_proof.region_key} ${eda.fanout_proof.infra_year} spend ${eda.fanout_proof.inflation_multiplier}x, from PHP ${eda.fanout_proof.true_spend_php_b.toFixed(2)}B to PHP ${(eda.fanout_proof.naive_spend_php_b / 1000).toFixed(2)}T.`}
            </p>

            <p className="text-sm text-ink-secondary">
              Out of 21 raw Bronze columns, {eda.inventory.bronze_missing_columns.length} have missing
              values:{' '}
              {eda.inventory.bronze_missing_columns
                .map((c) => `${BRONZE_COLUMN_LABELS[c.column] ?? c.column} (${c.missing_count.toLocaleString()})`)
                .join(', ')}
              . Standard spreadsheet date math still fails on
              every row because <code className="font-mono-tabular">StartDate</code> uses US
              MM/DD/YYYY ({dateFormats('start_date_raw')?.us_mm_dd_yyyy.toLocaleString()}),{' '}
              <code className="font-mono-tabular">CompletionDateOriginal</code>{' '}
              uses 13-digit Unix milliseconds (
              {dateFormats('completion_date_original_raw')?.unix_epoch_ms.toLocaleString()}), and{' '}
              <code className="font-mono-tabular">CompletionDateActual</code> uses ISO YYYY-MM-DD
              ({dateFormats('completion_date_actual_raw')?.iso_yyyy_mm_dd.toLocaleString()}). Most of
              the {summary.totals.psgc_mismatch_count} PSGC mismatches fall in two groups:{' '}
              {barmmMismatchCount(eda)} rows list a BARMM province under another region, and{' '}
              {regionIvbMismatchCount(eda)} Region IV-B rows name a province that belongs elsewhere.
              Instead of silently deleting these {eda.inventory.dq_findings_rows.toLocaleString()}{' '}
              findings, Silver keeps every row
              visible with audit flags while Quarantine blocks only math-breaking defects.
            </p>

            {trace24EE0036 && (
              <div className="rounded border border-hairline bg-canvas p-3.5 space-y-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <strong className="font-mono-tabular text-ink-primary">
                    Civic receipt: Contract {trace24EE0036.contract_id}
                  </strong>
                  <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-warn-bg text-warn-ink">
                    PSGC mismatch
                  </span>
                </div>
                <p className="text-ink-secondary">{trace24EE0036.project_description}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 font-mono-tabular text-ink-secondary">
                  <div>
                    Raw dates: {trace24EE0036.start_date_raw} /{' '}
                    {trace24EE0036.completion_date_original_raw} /{' '}
                    {trace24EE0036.completion_date_actual_raw}
                  </div>
                  <div>
                    Reported: {trace24EE0036.region_key} ({trace24EE0036.province_reported}) vs
                    PSGC {trace24EE0036.psgc_expected_region_key}
                  </div>
                </div>
              </div>
            )}

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
              <TermExplainer
                label="PSGC"
                term="PSGC"
                explanation="Philippine Standard Geographic Code maintained by the Philippine Statistics Authority (PSA). It maps every official province to exactly one region."
              />
              <TermExplainer
                label="Join fan-out"
                term="Join fan-out"
                explanation="Accidental row multiplication when joining a table of projects directly to 366 daily weather rows per year without aggregating weather to annual grain first."
              />
            </div>

            {renderMobileInlineChart('ch2')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              A PSGC mismatch or missing municipality is a clerical or administrative reporting
              error until field records show otherwise.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('dq')}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Open Data Quality monitor
              </button>
              <button
                type="button"
                onClick={() => onNavigate('projects', { contractId: '24EE0036' })}
                className="min-h-[44px] px-4 rounded border border-hairline bg-card text-ink-primary text-xs font-semibold cursor-pointer hover:bg-subtle transition-colors"
              >
                Inspect 24EE0036 in Projects
              </button>
            </div>
          </article>

          {/* Chapter 3 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch3 = el;
            }}
            data-chapter-id="ch3"
            data-revealed={revealed.ch3 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch3')}
            aria-labelledby="ch3-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch3' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 3 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-danger-bg text-danger-ink">
                {eda.budget_variance.over_abc_total_count} over ABC
              </span>
            </div>

            <h2 id="ch3-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Two common project sizes, tight ABC clustering, and{' '}
              {eda.budget_variance.multi_component_contract_ids} multi-component packages
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Typical projects sit at a median of{' '}
              <span className="font-mono-tabular">
                PHP {eda.cost_distribution.median_php_m.toFixed(2)}M
              </span>{' '}
              (mean{' '}
              <span className="font-mono-tabular">
                PHP {eda.cost_distribution.mean_php_m.toFixed(2)}M
              </span>
              , 5% trimmed mean{' '}
              <span className="font-mono-tabular">
                PHP {eda.cost_distribution.trimmed_mean_5pct_php_m.toFixed(2)}M
              </span>
              , IQR{' '}
              <span className="font-mono-tabular">
                PHP {eda.cost_distribution.iqr_php_m.toFixed(2)}M
              </span>
              , MAD{' '}
              <span className="font-mono-tabular">
                PHP {eda.cost_distribution.mad_php_m.toFixed(2)}M
              </span>
              ), with spending piling into two sharp bands: PHP 25M-50M (
              <span className="font-mono-tabular">{peak25to50?.count.toLocaleString()}</span> rows,
              PHP {peak25to50?.spend_php_b?.toFixed(2)}B) and PHP 75M-100M (
              <span className="font-mono-tabular">{peak75to100?.count.toLocaleString()}</span> rows,
              PHP {peak75to100?.spend_php_b?.toFixed(2)}B).
            </p>

            <p className="text-sm text-ink-secondary">
              About{' '}
              {share75to100}%
              of total spending sits right below the PHP 100M threshold. Against the
              legal Approved Budget for the Contract (ABC), the median bid lands at{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.median_pct.toFixed(2)}%
              </span>
              , and{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.exact_equal_abc_count.toLocaleString()}
              </span>{' '}
              projects match ABC to the exact centavo. Splitting the{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.over_abc_total_count}
              </span>{' '}
              over-ABC projects separates{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.over_abc_rounding_only_count}
              </span>{' '}
              tiny rounding overages (0.00% rounded) and{' '}
              <span className="font-mono-tabular">{overAbcMidCount}</span> rows within +1% from{' '}
              <span className="font-mono-tabular">{overAbcAboveOne?.count ?? 0}</span> material
              over-ABC awards (PHP {(overAbcAboveOne?.spend_php_b ?? 0).toFixed(2)}B
              {mostOverAbc.length > 0 &&
                `, led by ${mostOverAbc.map((c) => `${c.contract_id} at +${c.budget_variance_pct.toFixed(2)}%`).join(' and ')}`}
              ). At the negative extreme, {eda.budget_variance.min_pct.toFixed(2)}% reflects package
              splitting across{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.multi_component_contract_ids}
              </span>{' '}
              multi-component ContractIDs. In the source data edited {EXAMPLE_SOURCE_DATE}, the three
              rows of <code className="font-mono-tabular">23FA0034</code> (Baybay Seawall, Albay) sum
              to the exact PHP 118.74M parent ABC.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-3 gap-2">
              <TermExplainer
                label="ABC"
                term="ABC"
                explanation="Approved Budget for the Contract under RA 9184 and RA 12009: the legal ceiling price above which a bid should normally be rejected."
              />
              <TermExplainer
                label="Median"
                term="Median"
                explanation="The middle project cost when all projects are sorted from smallest to largest. Unlike the average, extreme mega-projects do not pull it upward."
              />
              <TermExplainer
                label="IQR"
                term="IQR"
                explanation="Interquartile Range (75th percentile minus 25th percentile). It measures the spread of the middle 50% of projects without distortion from outliers."
              />
            </div>

            {renderMobileInlineChart('ch3')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              Bids landing near or slightly above ABC are objective procurement audit signals, not
              legal findings of overpricing or collusion.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('projects', { anomaly: 'over_abc' })}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Filter Projects to Over ABC
              </button>
              <button
                type="button"
                onClick={() => onNavigate('projects', { contractId: '23FA0034' })}
                className="min-h-[44px] px-4 rounded border border-hairline bg-card text-ink-primary text-xs font-semibold cursor-pointer hover:bg-subtle transition-colors"
              >
                Inspect 23FA0034 package
              </button>
            </div>
          </article>

          {/* Chapter 4 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch4 = el;
            }}
            data-chapter-id="ch4"
            data-revealed={revealed.ch4 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch4')}
            aria-labelledby="ch4-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch4' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 4 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-warn-bg text-warn-ink">
                {eda.schedule_variance.over_30d_count.toLocaleString()} over 30 days late
              </span>
            </div>

            <h2 id="ch4-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Follow the clock ({eda.schedule_variance.over_30d_count.toLocaleString()} projects
              ran more than 30 days late)
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Out of {eda.schedule_variance.dated_count.toLocaleString()} projects with target
              dates, {eda.schedule_variance.late_count.toLocaleString()} (
              {eda.schedule_variance.late_pct.toFixed(2)}%) finished late,{' '}
              {eda.schedule_variance.early_count.toLocaleString()} finished early, and{' '}
              {eda.schedule_variance.on_time_count.toLocaleString()} were on time.
            </p>

            <p className="text-sm text-ink-secondary">
              On time includes {eda.schedule_variance.one_day_after_count.toLocaleString()} projects
              dated exactly one day after target. So large a spike, against almost none on other
              nearby days, looks like a date recording convention rather than real delay, but the
              source does not document it. Of the late projects,{' '}
              {late1to30?.count.toLocaleString()} slipped 2 to 30 days,{' '}
              {late31to180?.count.toLocaleString()} ran 1 to 6 months late, and{' '}
              {lateOver180?.count.toLocaleString()} (PHP {lateOver180?.spend_php_b?.toFixed(2)}B) ran
              more than 6 months late. The longest delay is{' '}
              {eda.schedule_variance.max_days?.toLocaleString()} days (
              <code className="font-mono-tabular">{longestDelay?.contract_id}</code>).{' '}
              {earlyOver30?.count.toLocaleString()} projects finished more than 30 days early.
            </p>

            <p className="text-sm text-ink-secondary">
              The completion window inflates the late count.{' '}
              {eda.schedule_variance.due_before_window_count.toLocaleString()} projects were due
              before {eda.coverage.completion_window_start}, so they are listed only because they
              finished after their due date, and{' '}
              {eda.schedule_variance.due_before_window_over_30d_count.toLocaleString()} of them were
              more than 30 days late. Without them, the rate falls from{' '}
              {eda.schedule_variance.over_30d_pct.toFixed(2)}% to{' '}
              {eda.schedule_variance.due_in_window_over_30d_pct.toFixed(2)}%.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3">
              <TermExplainer
                label="Schedule variance"
                term="Schedule variance"
                explanation="Actual completion date minus original target completion date, in calendar days. Negative numbers mean early completion; 0 or +1 counts as on time; +2 or more counts as late."
              />
            </div>

            {renderMobileInlineChart('ch4')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              The true late rate, because projects still unfinished in {windowEnd} are missing.
              The dates also do not record why a project slipped.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              {longestDelay && (
                <button
                  type="button"
                  onClick={() => onNavigate('projects', { contractId: longestDelay.contract_id })}
                  className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
                >
                  Inspect {longestDelay.contract_id} in Projects
                </button>
              )}
              <button
                type="button"
                onClick={() => onNavigate('projects')}
                className="min-h-[44px] px-4 rounded border border-hairline bg-card text-ink-primary text-xs font-semibold cursor-pointer hover:bg-subtle transition-colors"
              >
                Browse all Projects
              </button>
            </div>
          </article>

          {/* Chapter 5 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch5 = el;
            }}
            data-chapter-id="ch5"
            data-revealed={revealed.ch5 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch5')}
            aria-labelledby="ch5-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch5' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 5 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-danger-bg text-danger-ink">
                {highHhiCount} provinces &gt;= 2,500 HHI
              </span>
            </div>

            <h2 id="ch5-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              National competition (HHI {eda.national_hhi.toFixed(2)}) hides high local
              concentration
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Nationally, no single firm controls flood-control spending (HHI{' '}
              <span className="font-mono-tabular">{eda.national_hhi.toFixed(2)}</span>; top firm
              holds {summary.top_contractors[0]?.spend_share_pct.toFixed(2)}%). Among provinces with at
              least {eda.local_hhi_min_projects} projects, {highHhiCount} cross the 2,500 highly
              concentrated threshold.
              {jvMedianGapPct !== null &&
                ` The median joint venture project is ${Math.abs(jvMedianGapPct).toFixed(0)}% ${jvMedianGapPct >= 0 ? 'larger' : 'smaller'} than the median solo project.`}
            </p>

            <p className="text-sm text-ink-secondary">
              {highHhiCount > 0 &&
                `Above that threshold: ${highHhi.map((p) => `${formatPlace(p.province)} (HHI ${p.local_hhi.toLocaleString()}, ${p.project_count} projects)`).join(', ')}. In each, the top contractor holds at least ${Math.min(...highHhiTopShares).toFixed(0)}% of local spend, and up to ${Math.max(...highHhiTopShares).toFixed(0)}%. `}
              {largestModerateHhi.length > 0 &&
                `The largest moderately concentrated markets: ${largestModerateHhi.map((p) => `${formatPlace(p.province)} (HHI ${p.local_hhi.toLocaleString()}, ${p.project_count} projects worth PHP ${p.spend_php_b.toFixed(2)}B, ${p.unique_contractors} firms)`).join(' and ')}. `}
              Joint ventures (
              <span className="font-mono-tabular">{jvRow?.project_count.toLocaleString()}</span>{' '}
              projects, PHP {jvRow?.spend_php_b.toFixed(2)}B) carry a median value of{' '}
              <span className="font-mono-tabular">PHP {jvRow?.median_cost_php_m.toFixed(2)}M</span>{' '}
              versus{' '}
              <span className="font-mono-tabular">
                PHP {soloRow?.median_cost_php_m.toFixed(2)}M
              </span>{' '}
              for solo firms. Every coordinate ({eda.coordinates.in_ph_bounding_box_count.toLocaleString()}{' '}
              of {eda.coordinates.total_rows.toLocaleString()}) lands inside the Philippines
              bounding box
              {topSharedCoord &&
                `, though up to ${topSharedCoord.project_count} projects share one site pin (${formatPlace(topSharedCoord.sample_province)})`}
              .
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
              <TermExplainer
                label="Local HHI"
                term="Local HHI"
                explanation="Herfindahl-Hirschman Index computed inside one province rather than nationally (0 to 10,000). Scores from 1,500 to 2,499 are moderately concentrated; 2,500+ is highly concentrated."
              />
              <TermExplainer
                label="Joint venture"
                term="Joint venture"
                explanation="Two or more construction firms bidding together under one contract. Joint ventures typically pool bonding capacity and equipment for larger PHP 75M+ works."
              />
            </div>

            {renderMobileInlineChart('ch5')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              High local HHI in remote or mountainous provinces can reflect a small pool of licensed contractors able to mobilize heavy equipment,
              rather than anti-competitive behavior.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              {inspectProvinces.map((p) => (
                <button
                  key={p.province}
                  type="button"
                  onClick={() => onNavigate('projects', { province: p.province })}
                  className="min-h-[44px] px-4 rounded border border-hairline bg-card text-ink-primary text-xs font-semibold cursor-pointer hover:bg-subtle transition-colors"
                >
                  Inspect {formatPlace(p.province)} projects
                </button>
              ))}
            </div>
          </article>

          {/* Chapter 6 */}
          <article
            ref={(el) => {
              chapterRefs.current.ch6 = el;
            }}
            data-chapter-id="ch6"
            data-revealed={revealed.ch6 ? 'true' : 'false'}
            onFocus={() => setActiveChapter('ch6')}
            aria-labelledby="ch6-heading"
            className={`ledger-card story-chapter-card p-5 sm:p-6 space-y-4 ${
              activeChapter === 'ch6' ? 'border-spend' : ''
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                Chapter 6 of 6
              </span>
              <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-ok-bg text-ok-ink">
                Rule agreement F1 {evalReport.macro_f1.toFixed(4)}
              </span>
            </div>

            <h2 id="ch6-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Rainfall vs spend, and reading{' '}
              {eda.full_ledger_triage.generic_type_of_work_count.toLocaleString()} generic titles
              with rules and human review
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              {hubs.length > 0 &&
                `Across ${hubs.length} regional weather hubs (2021 to 2024), the wettest (${hubText(hubs[0])}) received ${formatPhpCompact(hubs[0].spendPhp)}, while the most funded (${hubText(topSpendHub)}) received ${formatPhpCompact(topSpendHub.spendPhp)}. `}
              Separately, because{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.generic_type_of_work_count.toLocaleString()}
              </span>{' '}
              projects ({eda.full_ledger_triage.generic_type_of_work_pct.toFixed(2)}%) share one
              vague label, our rule-based triage routes{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_count.toLocaleString()}
              </span>{' '}
              of {eda.full_ledger_triage.total_projects.toLocaleString()} full-ledger projects (
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_pct.toFixed(2)}%
              </span>
              ) to human review instead of guessing.
            </p>

            <p className="text-sm text-ink-secondary">
              Pairing Open-Meteo daily precipitation and PAGASA &gt;= 50 mm heavy-rain days with
              regional spend raises practical budget questions, while noting that flat, populated
              river basins (like Pampanga and Bulacan in Region III) flood from upstream mountain
              runoff even when local rain is lower. The 6-class rules agree with{' '}
              {evalReport.total_samples} rule-derived labels at{' '}
              <span className="font-mono-tabular">{evalReport.macro_f1.toFixed(4)}</span> Macro F1.
              That checks stability, not accuracy. The ML &amp; AI Lab shows a separate blind check. Running
              the same rules across all {eda.full_ledger_triage.total_projects.toLocaleString()} projects
              auto-approves{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.auto_approved_count.toLocaleString()}
              </span>{' '}
              clear structural descriptions and escalates{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_count.toLocaleString()}
              </span>{' '}
              because {(unclearTitles?.project_count ?? 0).toLocaleString()} (PHP{' '}
              {(unclearTitles?.spend_php_b ?? 0).toFixed(2)}B) omit the physical structure in their
              title, alongside {triggerCount('cost_exceeds_abc')} over-ABC,{' '}
              {triggerCount('high_value_contract')} high-value (&gt;= PHP 100M), and{' '}
              {triggerCount('psgc_region_mismatch')} PSGC mismatch triggers.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
              <TermExplainer
                label="PAGASA >= 50 mm"
                term="PAGASA >= 50 mm"
                explanation="Threshold for a PAGASA Yellow Weather Advisory (50 to 100 mm of rain in 24 hours), when flooding is possible in low-lying and river-basin areas."
              />
              <TermExplainer
                label="Macro F1"
                term="Macro F1"
                explanation="Average score across all 6 flood-control classes, weighted equally. Here it measures agreement with rule-derived labels, not accuracy."
              />
            </div>

            {renderMobileInlineChart('ch6')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              Rainfall alone does not measure flood risk, and an automated text classifier cannot
              infer a missing physical structure without reading engineering plans or Bills of
              Quantities.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('ai')}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Open ML &amp; AI Lab
              </button>
              <a
                href={NOTEBOOK_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="min-h-[44px] px-4 inline-flex items-center rounded border border-hairline bg-card text-ink-primary text-xs font-semibold hover:bg-subtle transition-colors"
              >
                Open interactive Marimo notebook
              </a>
            </div>
          </article>
        </div>

        {/* Desktop sticky chart pane */}
        {isDesktop && (
          <aside
            aria-label="Synchronized story visualization"
            className="lg:col-span-6 lg:sticky lg:top-24 space-y-4"
          >
            <div className="ledger-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-[11px] uppercase tracking-wider font-semibold text-spend">
                  Active visual · Chapter {activeChapterMeta.number} of 6
                </span>
                <span className="text-xs font-mono-tabular text-ink-secondary">
                  {formatPhpCompact(summary.totals.total_contract_cost_php)} verified
                </span>
              </div>

              <div className="space-y-1">
                <h2 className="text-base font-semibold text-ink-primary">{stickyChart.title}</h2>
                <p className="text-xs text-ink-secondary">{stickyChart.subtitle}</p>
              </div>

              {renderSubViewToggle(activeChapter)}

              <EChartBox
                option={stickyChart.option}
                height={360}
                ariaLabel={stickyChart.ariaLabel}
              />

              <div className="grid grid-cols-3 gap-2.5 pt-3 border-t border-hairline">
                {activeReceipts.map((r) => (
                  <div key={r.label} className="p-2.5 rounded bg-subtle">
                    <div className="text-[11px] text-ink-secondary">{r.label}</div>
                    <div className="font-mono-tabular text-sm font-semibold text-ink-primary mt-0.5">
                      {r.value}
                    </div>
                  </div>
                ))}
              </div>

              <div aria-live="polite" className="sr-only">
                Showing chart for Chapter {activeChapterMeta.number}: {stickyChart.title}
              </div>
            </div>

            <div className="ledger-card p-4 text-xs text-ink-secondary space-y-1.5">
              <div className="font-semibold text-ink-primary">
                Honest scope and methodological guardrails
              </div>
              <p>
                Every figure above traces to <code className="font-mono-tabular">eda.json</code>{' '}
                built from read-only DuckDB views. Audit flags mark projects for human inspection
                and do not constitute legal findings.
              </p>
            </div>
          </aside>
        )}
      </div>
    </section>
  );
}
