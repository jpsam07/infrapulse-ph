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
import { formatPhpCompact } from '../utils/format';
import { buildStoryChart, type ChapterId } from './storyCharts';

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
    { id: 'psgc', label: 'PSGC mismatches (60)' },
    { id: 'fanout', label: '366x join fan-out' },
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
  const late1to30 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (1-30d)');
  const late31to180 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (31-180d)');
  const lateOver180 = eda.schedule_variance.buckets.find((b) => b.label === 'Late (> 180d)');
  const earlyOver30 = eda.schedule_variance.buckets.find((b) => b.label === 'Early (> 30d)');

  const jvRow = eda.joint_ventures.find((r) => r.is_joint_venture);
  const soloRow = eda.joint_ventures.find((r) => !r.is_joint_venture);
  const highHhiCount = eda.local_hhi_top_provinces.filter((p) => p.local_hhi >= 2500).length;
  const topSharedCoord = eda.coordinates.top_shared_points[0];
  const trace24EE0036 = traceById.get('24EE0036');

  const activeChapterMeta =
    CHAPTER_ITEMS.find((item) => item.id === activeChapter) ?? CHAPTER_ITEMS[0];

  const activeReceipts = useMemo(() => {
    switch (activeChapter) {
      case 'ch1':
        return [
          { label: 'Validated contracts', value: eda.inventory.silver_rows.toLocaleString() },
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
          { label: 'Finished late', value: `${eda.schedule_variance.late_pct.toFixed(2)}%` },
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
          { label: 'Eval Macro F1', value: evalReport.macro_f1.toFixed(4) },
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
              Philippine flood-control data story
            </h1>
            <p className="text-sm text-ink-secondary">
              A plain-English tour of{' '}
              <strong className="font-mono-tabular text-ink-primary">
                {eda.inventory.silver_rows.toLocaleString()}
              </strong>{' '}
              public DPWH contracts worth{' '}
              <strong className="font-mono-tabular text-ink-primary">
                PHP {eda.cost_distribution.total_spend_php_b.toFixed(2)}B
              </strong>{' '}
              ({eda.inventory.min_year} to {eda.inventory.max_year}). Every chart, receipt, and
              caveat reads directly from the verified DuckDB snapshot.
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
              Reading PHP {eda.cost_distribution.total_spend_php_b.toFixed(2)}B in public records
              (and checking which years are complete)
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Between {eda.inventory.min_year} and {eda.inventory.max_year}, public DPWH records
              list{' '}
              <span className="font-mono-tabular">
                {eda.inventory.silver_rows.toLocaleString()}
              </span>{' '}
              flood-control contracts across{' '}
              <span className="font-mono-tabular">
                {eda.inventory.unique_contractors.toLocaleString()}
              </span>{' '}
              normalized contractors, yet{' '}
              <span className="font-mono-tabular">{coreYearsShare.toFixed(1)}%</span> (
              <span className="font-mono-tabular">{coreYearsCount.toLocaleString()}</span> rows) fall
              inside 2022 to 2024.
            </p>

            <p className="text-sm text-ink-secondary">
              Before drawing any trend line, a careful analyst checks whether every year has
              complete records. Years 2018 (7 rows), 2019 (3), 2020 (36), and 2025 (35) each hold
              less than 1% of the dataset. Plotting a smooth line from 2023 (PHP 203.22B) down to
              2025 (PHP 1.45B) would falsely imply flood funding vanished, when the cause is partial
              reporting. Across the ledger,{' '}
              <span className="font-mono-tabular">
                {eda.coverage.same_funding_and_infra_year_count.toLocaleString()}
              </span>{' '}
              contracts match their funding year to their infrastructure year.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
              <TermExplainer
                label="Coverage bias"
                term="Coverage bias"
                explanation="Skew caused when some years or groups are only partly recorded in a public dataset. Low 2018-2020 and 2025 counts reflect incomplete reporting, not real budget cuts."
              />
              <TermExplainer
                label="Static Gold snapshot"
                term="Static Gold snapshot"
                explanation="Pre-computed JSON files exported from DuckDB Gold models so the browser loads verified metrics in milliseconds with zero paid backend servers."
              />
            </div>

            {renderMobileInlineChart('ch1')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              Low totals in 2018 to 2020 and 2025 reflect partial public reporting, not real
              national budget cuts.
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
              Every complete row mixes three incompatible date formats, 666 rows (6.76%) omit a
              municipality, 60 rows list impossible province-region pairs, and a naive join to daily
              rainfall inflates Region III 2024 spend{' '}
              <span className="font-mono-tabular">
                {eda.fanout_proof?.inflation_multiplier ?? 366}x
              </span>{' '}
              from PHP {eda.fanout_proof?.true_spend_php_b.toFixed(2) ?? '35.25'}B to PHP{' '}
              {eda.fanout_proof ? (eda.fanout_proof.naive_spend_php_b / 1000).toFixed(2) : '12.90'}T.
            </p>

            <p className="text-sm text-ink-secondary">
              Out of 21 raw Bronze columns, only two have missing values: municipality (666) and
              original target completion date (4). Standard spreadsheet date math still fails on
              every row because <code className="font-mono-tabular">StartDate</code> uses US
              MM/DD/YYYY (9,855), <code className="font-mono-tabular">CompletionDateOriginal</code>{' '}
              uses 13-digit Unix milliseconds (9,851), and{' '}
              <code className="font-mono-tabular">CompletionDateActual</code> uses ISO YYYY-MM-DD
              (9,855). Geography breaks in two clusters across 60 PSGC mismatches: 26 BARMM
              provinces logged under Region IX or Region X, and 33 Region IV-B rows pointing
              elsewhere. Instead of silently deleting these 1,496 findings, Silver keeps every row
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
                explanation="Accidental row multiplication when joining a table of contracts directly to 366 daily weather rows per year without aggregating weather to annual grain first."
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
              Bimodal contract sizes, tight ABC clustering, and 109 multi-component packages
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Typical contracts sit at a median of{' '}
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
              Almost 39% of total spending sits right below the PHP 100M threshold. Against the
              legal Approved Budget for the Contract (ABC), the median bid lands at{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.median_pct.toFixed(2)}%
              </span>
              , and{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.exact_equal_abc_count.toLocaleString()}
              </span>{' '}
              contracts match ABC to the exact centavo. Splitting the{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.over_abc_total_count}
              </span>{' '}
              over-ABC contracts separates{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.over_abc_rounding_only_count}
              </span>{' '}
              tiny rounding overages (0.00% rounded) and{' '}
              <span className="font-mono-tabular">{overAbcMidCount}</span> rows within +1% from{' '}
              <span className="font-mono-tabular">{overAbcAboveOne?.count ?? 116}</span> material
              over-ABC awards (PHP {overAbcAboveOne?.spend_php_b?.toFixed(2) ?? '6.07'}B, led by{' '}
              <code className="font-mono-tabular">22JA0038</code> at +7.72% and{' '}
              <code className="font-mono-tabular">23I00087</code> at +3.26%). At the negative
              extreme, -97.52% on <code className="font-mono-tabular">23FA0034</code> (Baybay
              Seawall, Albay) is a package-splitting quirk across{' '}
              <span className="font-mono-tabular">
                {eda.budget_variance.multi_component_contract_ids}
              </span>{' '}
              multi-component ContractIDs, where three sub-rows sum to the exact PHP 118.74M parent
              ABC.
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
                explanation="The middle contract value when all contracts are sorted from smallest to largest. Unlike the average, extreme mega-projects do not pull it upward."
              />
              <TermExplainer
                label="IQR"
                term="IQR"
                explanation="Interquartile Range (75th percentile minus 25th percentile). It measures the spread of the middle 50% of contracts without distortion from outliers."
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
                {eda.schedule_variance.late_count.toLocaleString()} late
              </span>
            </div>

            <h2 id="ch4-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Follow the clock ({eda.schedule_variance.late_count.toLocaleString()} late
              completions, stretching up to 4.5 years)
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Out of{' '}
              <span className="font-mono-tabular">
                {eda.schedule_variance.dated_count.toLocaleString()}
              </span>{' '}
              contracts with target dates,{' '}
              <span className="font-mono-tabular">
                {eda.schedule_variance.late_count.toLocaleString()}
              </span>{' '}
              ({eda.schedule_variance.late_pct.toFixed(2)}%) finished late,{' '}
              <span className="font-mono-tabular">
                {eda.schedule_variance.early_count.toLocaleString()}
              </span>{' '}
              finished early, and{' '}
              <span className="font-mono-tabular">{eda.schedule_variance.on_time_count}</span>{' '}
              finished on the exact target date.
            </p>

            <p className="text-sm text-ink-secondary">
              The median contract finished{' '}
              <span className="font-mono-tabular">+{eda.schedule_variance.median_days}</span> day
              late, while the average reads{' '}
              <span className="font-mono-tabular">{eda.schedule_variance.mean_days}</span> days
              early because{' '}
              <span className="font-mono-tabular">
                {earlyOver30?.count.toLocaleString() ?? '2,531'}
              </span>{' '}
              projects closed more than 30 days ahead of target (up to{' '}
              <span className="font-mono-tabular">
                {Math.abs(eda.schedule_variance.min_days ?? 327)}
              </span>{' '}
              days early). Most delays ({late1to30?.count.toLocaleString() ?? '4,572'}) slipped by 1
              to 30 days, yet {late31to180?.count.toLocaleString() ?? '620'} ran 1 to 6 months late
              and {lateOver180?.count.toLocaleString() ?? '291'} (PHP{' '}
              {lateOver180?.spend_php_b?.toFixed(2) ?? '12.44'}B) ran more than 6 months behind
              schedule. The four longest delays (<code className="font-mono-tabular">18EB0118</code>{' '}
              at +{eda.schedule_variance.max_days?.toLocaleString() ?? '1,628'} days, plus{' '}
              <code className="font-mono-tabular">18EB0112</code>,{' '}
              <code className="font-mono-tabular">18EB0114</code>, and{' '}
              <code className="font-mono-tabular">18EB0117</code>) all began on 2018-04-20 in
              Occidental Mindoro.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3">
              <TermExplainer
                label="Schedule variance"
                term="Schedule variance"
                explanation="Actual completion date minus original target completion date, in calendar days. Negative numbers mean early completion; positive numbers mean days late."
              />
            </div>

            {renderMobileInlineChart('ch4')}

            <div className="p-3 rounded border border-hairline bg-subtle text-xs text-ink-secondary">
              <strong className="font-semibold text-ink-primary">What this data cannot prove:</strong>{' '}
              Public contract dates do not record why a project slipped (weather suspensions,
              right-of-way disputes, pandemic shutdowns, or contractor performance).
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('projects', { contractId: '18EB0118' })}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Inspect 18EB0118 in Projects
              </button>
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
              holds 1.51%). Inside provinces with at least {eda.local_hhi_min_projects} contracts,
              four markets cross the 2,500 highly concentrated threshold, and joint ventures win
              contracts 60% larger at the median than solo firms.
            </p>

            <p className="text-sm text-ink-secondary">
              Muntinlupa City (HHI 3,055.6, 21 contracts), Apayao (2,834.0, 34), Ifugao (2,570.1,
              27), and Las Piñas City (2,530.8, 30) each have one contractor holding 46% to 53% of
              local spend. Larger provincial markets also cross into moderate concentration, led by
              Abra (2,399.6 across 105 contracts worth PHP 7.65B and 12 firms) and Bukidnon (1,939.2
              across 110 contracts worth PHP 7.70B). Joint ventures (
              <span className="font-mono-tabular">{jvRow?.project_count.toLocaleString()}</span>{' '}
              contracts, PHP {jvRow?.spend_php_b.toFixed(2)}B) carry a median value of{' '}
              <span className="font-mono-tabular">PHP {jvRow?.median_cost_php_m.toFixed(2)}M</span>{' '}
              versus{' '}
              <span className="font-mono-tabular">
                PHP {soloRow?.median_cost_php_m.toFixed(2)}M
              </span>{' '}
              for solo firms. Every coordinate ({eda.coordinates.in_ph_bounding_box_count.toLocaleString()}{' '}
              of {eda.coordinates.total_rows.toLocaleString()}) lands inside the Philippines
              bounding box, though up to {topSharedCoord?.project_count ?? 10} contracts share one
              site pin ({topSharedCoord?.sample_province ?? 'CEBU'}).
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
              High local HHI in remote or mountainous provinces (such as Apayao, Ifugao, or Abra)
              can reflect a small pool of licensed contractors able to mobilize heavy equipment,
              rather than anti-competitive behavior.
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                type="button"
                onClick={() => onNavigate('projects', { province: 'ABRA' })}
                className="min-h-[44px] px-4 rounded bg-active text-on-active text-xs font-semibold cursor-pointer hover:opacity-90 transition-opacity"
              >
                Inspect Abra contracts
              </button>
              <button
                type="button"
                onClick={() => onNavigate('projects', { province: 'MUNTINLUPA CITY' })}
                className="min-h-[44px] px-4 rounded border border-hairline bg-card text-ink-primary text-xs font-semibold cursor-pointer hover:bg-subtle transition-colors"
              >
                Inspect Muntinlupa contracts
              </button>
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
                Macro F1 {evalReport.macro_f1.toFixed(4)}
              </span>
            </div>

            <h2 id="ch6-heading" className="font-editorial text-xl font-semibold text-ink-primary">
              Rainfall vs spend, and reading{' '}
              {eda.full_ledger_triage.generic_type_of_work_count.toLocaleString()} generic titles
              safely with AI and humans
            </h2>

            <p className="text-sm font-medium text-ink-primary">
              Across 8 regional weather hubs (2021 to 2024), the wettest hub (Region XI, 3,666
              mm/yr) received PHP 20.53B while Region III (2,282 mm/yr) received PHP 97.30B.
              Separately, because{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.generic_type_of_work_count.toLocaleString()}
              </span>{' '}
              contracts ({eda.full_ledger_triage.generic_type_of_work_pct.toFixed(2)}%) share one
              vague label, our evaluated AI triage routes{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_count.toLocaleString()}
              </span>{' '}
              of {eda.full_ledger_triage.total_projects.toLocaleString()} full-ledger contracts (
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_pct.toFixed(2)}%
              </span>
              ) to human review instead of guessing.
            </p>

            <p className="text-sm text-ink-secondary">
              Pairing Open-Meteo daily precipitation and PAGASA &gt;= 50 mm heavy-rain days with
              regional spend raises practical budget questions, while noting that flat, populated
              river basins (like Pampanga and Bulacan in Region III) flood from upstream mountain
              runoff even when local rain is lower. On our 150-row hand-labeled evaluation set, the
              6-class classifier scores{' '}
              <span className="font-mono-tabular">{evalReport.macro_f1.toFixed(4)}</span> Macro F1
              and <span className="font-mono-tabular">{evalReport.expected_calibration_error.toFixed(4)}</span>{' '}
              ECE ({evalReport.escalation_rate_pct.toFixed(2)}% escalated, catching all 3 errors
              below 80% confidence). Running that exact model across all 9,855 contracts
              auto-approves{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.auto_approved_count.toLocaleString()}
              </span>{' '}
              clear structural descriptions and escalates{' '}
              <span className="font-mono-tabular">
                {eda.full_ledger_triage.escalated_count.toLocaleString()}
              </span>{' '}
              because 5,781 (PHP 337.69B) omit the physical structure in their title, alongside 770
              over-ABC, 599 high-value (&gt;= PHP 100M), and 60 PSGC mismatch triggers.
            </p>

            <div className="rounded border border-hairline bg-canvas p-3 grid grid-cols-1 sm:grid-cols-3 gap-2">
              <TermExplainer
                label="PAGASA >= 50 mm"
                term="PAGASA >= 50 mm"
                explanation="Threshold for a PAGASA Yellow Weather Advisory (50 to 100 mm of rain in 24 hours), when flooding is possible in low-lying and river-basin areas."
              />
              <TermExplainer
                label="Macro F1"
                term="Macro F1"
                explanation="Unweighted average accuracy balance across all 6 flood-control classes, giving rare categories like dredging equal weight to large ones."
              />
              <TermExplainer
                label="ECE"
                term="ECE"
                explanation="Expected Calibration Error measures how closely predicted confidence matches real-world accuracy. Lower values mean confidence scores are trustworthy."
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
                Open AI Triage Lab
              </button>
              <a
                href={NOTEBOOK_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="min-h-[44px] px-4 inline-flex items-center rounded border border-hairline bg-card text-ink-primary text-xs font-semibold hover:bg-subtle transition-colors"
              >
                Try the triage simulator in Marimo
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
                built from read-only DuckDB views. Audit flags mark contracts for human inspection
                and do not constitute legal findings.
              </p>
            </div>
          </aside>
        )}
      </div>
    </section>
  );
}
