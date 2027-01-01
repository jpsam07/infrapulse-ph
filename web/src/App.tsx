import { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { DataDates } from './components/DataDates';
import { ARCHITECTURE_DIAGRAM_URL, NOTEBOOK_URL } from './config/links';
import { useTheme } from './hooks/useTheme';
import type {
  ActiveTab,
  BlindEvalReport,
  DqData,
  EdaReport,
  EvalReport,
  InferentialStatsReport,
  LineageManifest,
  MlRiskReport,
  ProjectDeepLinkFilter,
  ProjectRecord,
  RawProjectsPayload,
  RefreshRecord,
  SearchEvalBundle,
  SummaryData,
} from './types';
import { unpackProjects } from './utils/format';
import { StoryView } from './views/StoryView';

const OverviewView = lazy(() => import('./views/OverviewView').then((m) => ({ default: m.OverviewView })));
const ProjectsView = lazy(() => import('./views/ProjectsView').then((m) => ({ default: m.ProjectsView })));
const UnfinishedView = lazy(() => import('./views/UnfinishedView').then((m) => ({ default: m.UnfinishedView })));
const DataQualityView = lazy(() => import('./views/DataQualityView').then((m) => ({ default: m.DataQualityView })));
const AiTriageView = lazy(() => import('./views/AiTriageView').then((m) => ({ default: m.AiTriageView })));

const NAV_TABS: { id: ActiveTab; label: string }[] = [
  { id: 'story', label: 'Story' },
  { id: 'overview', label: 'Overview' },
  { id: 'projects', label: 'Projects' },
  { id: 'unfinished', label: 'Unfinished' },
  { id: 'dq', label: 'Data Quality' },
  { id: 'ai', label: 'ML & AI Lab' },
];

const OPTIONAL_DEV_API_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '';

export function App() {
  const { theme, toggleTheme, chartPalette } = useTheme();
  const [activeTab, setActiveTab] = useState<ActiveTab>('story');
  const [projectsPreset, setProjectsPreset] = useState<ProjectDeepLinkFilter | null>(null);
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [eda, setEda] = useState<EdaReport | null>(null);
  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [dq, setDq] = useState<DqData | null>(null);
  const [blindEval, setBlindEval] = useState<BlindEvalReport | null>(null);
  const [evalReport, setEvalReport] = useState<EvalReport | null>(null);
  const [lineage, setLineage] = useState<LineageManifest | null>(null);
  const [searchEval, setSearchEval] = useState<SearchEvalBundle | null>(null);
  const [mlRisk, setMlRisk] = useState<MlRiskReport | null>(null);
  const [statsReport, setStatsReport] = useState<InferentialStatsReport | null>(null);
  const [refresh, setRefresh] = useState<RefreshRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const navigateTo = useCallback((tab: ActiveTab, preset?: ProjectDeepLinkFilter) => {
    if (tab === 'projects') {
      setProjectsPreset(preset ? { ...preset, nonce: Date.now() } : { nonce: Date.now() });
    }
    setActiveTab(tab);
    if (typeof window !== 'undefined') {
      const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: prefersReduced ? 'auto' : 'smooth' });
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [sumRes, edaRes, projRes, dqRes, evalRes, linRes, searchEvalRes, mlRes, statsRes, blindRes] = await Promise.all([
          fetch('./data/summary.json'),
          fetch('./data/eda.json'),
          fetch('./data/projects.json'),
          fetch('./data/dq.json'),
          fetch('./data/eval.json'),
          fetch('./data/lineage.json'),
          fetch('./data/search_eval.json'),
          fetch('./data/ml_risk.json'),
          fetch('./data/stats.json'),
          fetch('./data/blind_eval.json'),
        ]);
        if (!sumRes.ok || !edaRes.ok || !projRes.ok || !dqRes.ok || !evalRes.ok) {
          throw new Error('The data files could not be loaded.');
        }
        const [sumJson, edaJson, projJson, dqJson, evalJson] = (await Promise.all([
          sumRes.json(),
          edaRes.json(),
          projRes.json(),
          dqRes.json(),
          evalRes.json(),
        ])) as [SummaryData, EdaReport, RawProjectsPayload, DqData, EvalReport];
        const linJson = linRes.ok ? ((await linRes.json()) as LineageManifest) : null;
        const searchEvalJson = searchEvalRes.ok
          ? ((await searchEvalRes.json()) as SearchEvalBundle)
          : null;
        const mlJson = mlRes.ok ? ((await mlRes.json()) as MlRiskReport) : null;
        const statsJson = statsRes.ok ? ((await statsRes.json()) as InferentialStatsReport) : null;
        // The site works without the run record, so a missing or broken one only hides its dates
        const refreshJson = await fetch('./data/refresh.json')
          .then((res) => (res.ok ? (res.json() as Promise<RefreshRecord>) : null))
          .catch(() => null);
        const blindJson = blindRes.ok ? ((await blindRes.json()) as BlindEvalReport) : null;

        if (!cancelled) {
          setSummary(sumJson);
          setEda(edaJson);
          setProjects(unpackProjects(projJson));
          setDq(dqJson);
          setEvalReport(evalJson);
          setLineage(linJson);
          setSearchEval(searchEvalJson);
          setMlRisk(mlJson);
          setStatsReport(statsJson);
          setBlindEval(blindJson);
          setRefresh(refreshJson);
          setLoading(false);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Unexpected data load error.');
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col bg-canvas text-ink-primary">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="sticky top-0 z-30 bg-card border-b border-hairline">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <svg
              width="32"
              height="32"
              viewBox="0 0 36 36"
              fill="none"
              aria-hidden="true"
              className="shrink-0"
            >
              <rect x="2" y="2" width="32" height="32" rx="7" fill="#14171A" stroke="#2E343B" strokeWidth="1" />
              <rect x="7" y="19" width="4" height="10" rx="1" fill="#697077" opacity="0.7" />
              <rect x="14" y="14" width="4" height="15" rx="1" fill="#60A5FA" opacity="0.9" />
              <rect x="21" y="9" width="4" height="20" rx="1" fill="#2DD4BF" opacity="0.95" />
              <path
                d="M5.5 20.5H11L14.5 13L18.5 23.5L22.5 11.5L25.5 17.5H30.5"
                stroke="#F8F7F4"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="30.5" cy="17.5" r="2" fill="#2DD4BF" />
            </svg>
            <span className="font-editorial text-xl font-semibold text-ink-primary">
              InfraPulse PH
            </span>
            <span className="hidden sm:inline-block px-2.5 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-subtle text-ink-secondary">
              {summary
                ? `${summary.totals.project_count.toLocaleString()} completed projects`
                : 'Completed projects'}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <nav aria-label="Primary sections" className="flex flex-wrap items-center gap-1">
              {NAV_TABS.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  aria-current={activeTab === tab.id ? 'page' : undefined}
                  onClick={() => navigateTo(tab.id)}
                  className={`min-h-[44px] px-3.5 text-sm font-medium rounded cursor-pointer ${
                    activeTab === tab.id
                      ? 'bg-active text-on-active'
                      : 'text-ink-secondary hover:bg-subtle hover:text-ink-primary'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </nav>

            <button
              type="button"
              onClick={toggleTheme}
              aria-pressed={theme === 'dark'}
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              className="min-h-[44px] min-w-[44px] flex items-center justify-center rounded border border-hairline bg-card text-ink-primary hover:bg-subtle cursor-pointer transition-colors"
            >
              {theme === 'dark' ? (
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <circle cx="12" cy="12" r="4.5" stroke="currentColor" strokeWidth="1.75" />
                  <path
                    d="M12 2.5V5M12 19V21.5M4.93 4.93L6.7 6.7M17.3 17.3L19.07 19.07M2.5 12H5M19 12H21.5M4.93 19.07L6.7 17.3M17.3 6.7L19.07 4.93"
                    stroke="currentColor"
                    strokeWidth="1.75"
                    strokeLinecap="round"
                  />
                </svg>
              ) : (
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path
                    d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7Z"
                    stroke="currentColor"
                    strokeWidth="1.75"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              )}
            </button>
          </div>
        </div>
      </header>

      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {loading && (
          <div role="status" className="ledger-card p-8 text-sm text-ink-secondary">
            Loading flood-control data...
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="ledger-card p-6 border-danger-ink bg-danger-bg text-danger-ink text-sm"
          >
            <strong>Unable to load static snapshot:</strong> {error}. Run{' '}
            <code className="font-mono-tabular">uv run infrapulse export-bi</code> and sync{' '}
            <code className="font-mono-tabular">web/public/data/</code>.
          </div>
        )}

        {!loading && !error && summary && (
          <DataDates sourceLastEdited={summary.source_last_edited} refresh={refresh} />
        )}

        {!loading && !error && summary && eda && dq && evalReport && (
          <Suspense
            fallback={
              <div role="status" className="ledger-card p-8 text-sm text-ink-secondary">
                Loading view...
              </div>
            }
          >
            {activeTab === 'story' && (
              <StoryView
                eda={eda}
                summary={summary}
                evalReport={evalReport}
                chartPalette={chartPalette}
                onNavigate={navigateTo}
              />
            )}
            {activeTab === 'overview' && (
              <OverviewView
                summary={summary}
                statsReport={statsReport}
                genericWorkTypePct={eda.full_ledger_triage.generic_type_of_work_pct}
                chartPalette={chartPalette}
              />
            )}
            {activeTab === 'projects' && (
              <ProjectsView projects={projects} initialFilter={projectsPreset} />
            )}
            {activeTab === 'unfinished' && <UnfinishedView chartPalette={chartPalette} />}
            {activeTab === 'dq' && (
              <DataQualityView
                dq={dq}
                summary={summary}
                lineage={lineage}
                searchEval={searchEval}
              />
            )}
            {activeTab === 'ai' && (
              <AiTriageView
                evalReport={evalReport}
                blindEval={blindEval}
                mlRisk={mlRisk}
                projects={projects}
                searchEval={searchEval}
                liveApiBaseUrl={OPTIONAL_DEV_API_URL}
                chartPalette={chartPalette}
              />
            )}
          </Suspense>
        )}
      </main>

      <footer className="border-t border-hairline bg-card mt-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-3 text-xs text-ink-muted">
          <span>
            InfraPulse PH · Public data: BetterGov.PH DPWH (MIT), PSA PSGC, Open-Meteo (CC BY 4.0)
          </span>
          <div className="flex flex-wrap items-center gap-4">
            <a
              href={NOTEBOOK_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="text-ink-secondary hover:text-ink-primary underline underline-offset-2"
            >
              Open interactive Marimo notebook
            </a>
            <a
              href={ARCHITECTURE_DIAGRAM_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="text-ink-secondary hover:text-ink-primary underline underline-offset-2"
            >
              Architecture diagram
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
