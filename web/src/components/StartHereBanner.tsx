import { useState } from 'react';
import { NOTEBOOK_URL } from '../config/links';

interface StartHereBannerProps {
  projectCount: number;
  genericWorkTypePct: number;
}

export function StartHereBanner({ projectCount, genericWorkTypePct }: StartHereBannerProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <aside
      aria-label="Plain-English orientation guide"
      className="ledger-card p-4 sm:p-5 bg-card border-hairline space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5 max-w-2xl">
          <div className="text-xs font-semibold uppercase tracking-wider text-spend">
            New to Philippine flood-control data?
          </div>
          <p className="text-sm text-ink-primary">
            This ledger checks {projectCount.toLocaleString()} completed DPWH projects against official PSA
            geographic codes and daily rainfall. Tap any <strong>?</strong> icon for plain-English definitions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            aria-expanded={expanded}
            aria-controls="start-here-guide-panel"
            className="min-h-[44px] px-3.5 rounded border border-hairline bg-subtle text-xs font-semibold text-ink-primary hover:bg-canvas cursor-pointer transition-colors"
          >
            {expanded ? 'Hide 60-second guide' : 'Read 60-second guide'}
          </button>

          <a
            href={NOTEBOOK_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="min-h-[44px] px-3.5 inline-flex items-center rounded bg-active text-on-active text-xs font-semibold hover:opacity-90 transition-opacity"
          >
            Open interactive Marimo notebook
          </a>
        </div>
      </div>

      {expanded && (
        <div
          id="start-here-guide-panel"
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-3 border-t border-hairline text-xs text-ink-secondary"
        >
          <div className="p-3 rounded bg-subtle space-y-1">
            <div className="font-semibold text-ink-primary">1. Budget ceiling (ABC)</div>
            <p>
              Under Philippine procurement law (RA 9184 and RA 12009), the Approved Budget for the
              Contract (ABC) is the legal maximum bid price. Flagged over-ABC rows signal projects
              worth auditing.
            </p>
          </div>

          <div className="p-3 rounded bg-subtle space-y-1">
            <div className="font-semibold text-ink-primary">2. Map truth check (PSGC)</div>
            <p>
              PSA PSGC maps every province to one official region. Checking it catches mix-ups like
              contract <code className="font-mono-tabular">24EE0036</code> in Roxas, Palawan being
              tagged under Isabela province.
            </p>
          </div>

          <div className="p-3 rounded bg-subtle space-y-1">
            <div className="font-semibold text-ink-primary">3. Heavy rain (&gt;= 50 mm)</div>
            <p>
              PAGASA issues a Yellow Weather Advisory at 50 to 100 mm of 24-hour rain (flooding
              possible in low-lying areas). Daily Open-Meteo rainfall lets us compare budgets with
              weather.
            </p>
          </div>

          <div className="p-3 rounded bg-subtle space-y-1">
            <div className="font-semibold text-ink-primary">4. Rule-based triage + human review</div>
            <p>
              Because {genericWorkTypePct.toFixed(2)}% of projects share one vague DPWH label, a 6-class rule set
              identifies physical structures and escalates uncertain, over-ABC, or PHP 100M+ rows to
              humans.
            </p>
          </div>
        </div>
      )}
    </aside>
  );
}
