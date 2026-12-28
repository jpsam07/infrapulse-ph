import { useEffect, useState } from 'react';
import type {
  ActiveTab,
  DqData,
  EvalReport,
  LineageManifest,
  ProjectRecord,
  RawProjectsPayload,
  SummaryData,
} from './types';
import { unpackProjects } from './utils/format';
import { OverviewView } from './views/OverviewView';
import { ProjectsView } from './views/ProjectsView';
import { DataQualityView } from './views/DataQualityView';
import { AiTriageView } from './views/AiTriageView';

const NAV_TABS: { id: ActiveTab; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'projects', label: 'Projects' },
  { id: 'dq', label: 'Data Quality' },
  { id: 'ai', label: 'AI Triage Lab' },
];

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('overview');
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [dq, setDq] = useState<DqData | null>(null);
  const [evalReport, setEvalReport] = useState<EvalReport | null>(null);
  const [lineage, setLineage] = useState<LineageManifest | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [liveApiBaseUrl, setLiveApiBaseUrl] = useState('');
  const [showApiConfig, setShowApiConfig] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [sumRes, projRes, dqRes, evalRes, linRes] = await Promise.all([
          fetch('./data/summary.json'),
          fetch('./data/projects.json'),
          fetch('./data/dq.json'),
          fetch('./data/eval.json'),
          fetch('./data/lineage.json'),
        ]);
        if (!sumRes.ok || !projRes.ok || !dqRes.ok || !evalRes.ok) {
          throw new Error('Static Gold snapshot files could not be loaded.');
        }
        const [sumJson, projJson, dqJson, evalJson] = (await Promise.all([
          sumRes.json(),
          projRes.json(),
          dqRes.json(),
          evalRes.json(),
        ])) as [SummaryData, RawProjectsPayload, DqData, EvalReport];
        const linJson = linRes.ok ? ((await linRes.json()) as LineageManifest) : null;

        if (!cancelled) {
          setSummary(sumJson);
          setProjects(unpackProjects(projJson));
          setDq(dqJson);
          setEvalReport(evalJson);
          setLineage(linJson);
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
    <div className="min-h-screen flex flex-col">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <header className="sticky top-0 z-30 bg-[#FFFFFF] border-b border-[#E4E2DC]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="font-editorial text-xl font-semibold text-[#14171A]">
              InfraPulse PH
            </span>
            <span className="px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#F2F0EC] text-[#4F565E]">
              {liveApiBaseUrl.trim() ? 'Live API Mode' : 'Static Gold'}
            </span>
          </div>

          <nav aria-label="Primary sections" className="flex flex-wrap items-center gap-1">
            {NAV_TABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                aria-current={activeTab === tab.id ? 'page' : undefined}
                onClick={() => setActiveTab(tab.id)}
                className={`min-h-[44px] px-3.5 text-sm font-medium rounded cursor-pointer transition-colors ${
                  activeTab === tab.id
                    ? 'bg-[#14171A] text-white'
                    : 'text-[#4F565E] hover:bg-[#F2F0EC] hover:text-[#14171A]'
                }`}
              >
                {tab.label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setShowApiConfig((v) => !v)}
              aria-expanded={showApiConfig}
              className="min-h-[44px] px-3 text-xs font-medium text-[#1B5E9E] hover:underline cursor-pointer"
            >
              API toggle
            </button>
          </nav>
        </div>

        {showApiConfig && (
          <div className="border-t border-[#E4E2DC] bg-[#F8F7F4]">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center gap-3 text-xs">
              <label htmlFor="api-base-url" className="font-medium text-[#4F565E]">
                Optional local FastAPI URL (leave blank for 100% static Gold snapshot):
              </label>
              <input
                id="api-base-url"
                type="url"
                value={liveApiBaseUrl}
                onChange={(e) => setLiveApiBaseUrl(e.target.value)}
                placeholder="http://127.0.0.1:8000"
                className="min-h-[44px] px-3 rounded border border-[#E4E2DC] bg-white font-mono-tabular text-xs w-64"
              />
            </div>
          </div>
        )}
      </header>

      <main id="main-content" className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {loading && (
          <div role="status" className="ledger-card p-8 text-sm text-[#4F565E]">
            Loading verified Gold flood-control snapshot...
          </div>
        )}

        {error && (
          <div role="alert" className="ledger-card p-6 border-[#991B1B] bg-[#FEE2E2] text-[#991B1B] text-sm">
            <strong>Unable to load static snapshot:</strong> {error}. Run{' '}
            <code className="font-mono-tabular">uv run infrapulse export-bi</code> and sync{' '}
            <code className="font-mono-tabular">web/public/data/</code>.
          </div>
        )}

        {!loading && !error && summary && dq && evalReport && (
          <>
            {activeTab === 'overview' && <OverviewView summary={summary} />}
            {activeTab === 'projects' && <ProjectsView projects={projects} />}
            {activeTab === 'dq' && (
              <DataQualityView dq={dq} summary={summary} lineage={lineage} />
            )}
            {activeTab === 'ai' && (
              <AiTriageView evalReport={evalReport} liveApiBaseUrl={liveApiBaseUrl} />
            )}
          </>
        )}
      </main>

      <footer className="border-t border-[#E4E2DC] bg-[#FFFFFF] mt-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-2 text-xs text-[#697077]">
          <span>
            InfraPulse PH · Public data: BetterGov.PH DPWH (MIT), PSA PSGC, Open-Meteo (CC BY 4.0)
          </span>
          <span className="font-mono-tabular">
            {summary ? `Snapshot ${summary.exported_at_utc.slice(0, 10)}` : ''}
          </span>
        </div>
      </footer>
    </div>
  );
}
