import { useMemo } from 'react';
import type * as echarts from 'echarts';
import { EChartBox } from '../components/EChartBox';
import { PhilippinesRegionalMap } from '../components/PhilippinesRegionalMap';
import { StartHereBanner } from '../components/StartHereBanner';
import { TermExplainer } from '../components/TermExplainer';
import type { ChartPalette } from '../hooks/useTheme';
import type { InferentialStatsReport, SummaryData } from '../types';
import { formatPhpCompact } from '../utils/format';
import { rainfallByHub } from '../utils/rainfall';

interface OverviewViewProps {
  summary: SummaryData;
  statsReport?: InferentialStatsReport | null;
  genericWorkTypePct: number;
  chartPalette: ChartPalette;
}

export function OverviewView({ summary, statsReport, genericWorkTypePct, chartPalette }: OverviewViewProps) {
  const { totals, regional_summary, top_contractors, rainfall_vs_spend } = summary;

  const regionalChartOption = useMemo<echarts.EChartsOption>(() => {
    const top10 = [...regional_summary].slice(0, 10).reverse();
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: chartPalette.surfaceCard,
        borderColor: chartPalette.borderHairline,
        textStyle: {
          color: chartPalette.inkPrimary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 12,
        },
      },
      grid: { left: 96, right: 44, top: 16, bottom: 38, containLabel: true },
      xAxis: {
        type: 'value',
        name: 'PHP Billions',
        nameLocation: 'middle',
        nameGap: 24,
        nameTextStyle: { color: chartPalette.inkSecondary, fontSize: 11 },
        axisLabel: {
          color: chartPalette.inkSecondary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 11,
        },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
        splitLine: { lineStyle: { color: chartPalette.borderHairline, type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: top10.map((r) => r.region_key),
        axisLabel: { color: chartPalette.inkPrimary, fontWeight: 500, fontSize: 12 },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
      },
      series: [
        {
          name: 'Contract Cost (PHP B)',
          type: 'bar',
          barMaxWidth: 20,
          data: top10.map((r) => Number((r.total_contract_cost_php / 1e9).toFixed(2))),
          itemStyle: { color: chartPalette.signalSpend, borderRadius: [0, 3, 3, 0] },
          label: {
            show: true,
            position: 'right',
            color: chartPalette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
            formatter: '{c}B',
          },
        },
      ],
    };
  }, [regional_summary, chartPalette]);

  const rainfallChartOption = useMemo<echarts.EChartsOption>(() => {
    const points = rainfall_vs_spend.map((row) => ({
      value: [
        row.annual_precipitation_mm,
        Number((row.total_contract_cost_php / 1e9).toFixed(2)),
        row.heavy_rain_days,
        `${row.region_key} (${row.infra_year})`,
      ],
    }));

    return {
      tooltip: {
        trigger: 'item',
        backgroundColor: chartPalette.surfaceCard,
        borderColor: chartPalette.borderHairline,
        textStyle: {
          color: chartPalette.inkPrimary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 12,
        },
        formatter: (params: unknown) => {
          const p = params as { value: [number, number, number, string] };
          const [rain, spend, heavy, label] = p.value;
          return `${label}<br/>Spend: PHP ${spend.toFixed(2)}B<br/>Rainfall: ${rain.toFixed(0)} mm<br/>Heavy rain days: ${heavy}`;
        },
      },
      grid: { left: 68, right: 24, top: 24, bottom: 48, containLabel: true },
      xAxis: {
        type: 'value',
        name: 'Annual Precipitation (mm)',
        nameLocation: 'middle',
        nameGap: 28,
        nameTextStyle: { color: chartPalette.inkSecondary, fontSize: 11 },
        axisLabel: {
          color: chartPalette.inkSecondary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 11,
        },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
        splitLine: { lineStyle: { color: chartPalette.borderHairline, type: 'dashed' } },
      },
      yAxis: {
        type: 'value',
        name: 'Spend (PHP B)',
        nameLocation: 'middle',
        nameRotate: 90,
        nameGap: 44,
        nameTextStyle: { color: chartPalette.inkSecondary, fontSize: 11 },
        axisLabel: {
          color: chartPalette.inkSecondary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 11,
        },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
        splitLine: { lineStyle: { color: chartPalette.borderHairline, type: 'dashed' } },
      },
      series: [
        {
          name: 'Region-Year',
          type: 'scatter',
          symbolSize: (val: number[]) => Math.max(10, Math.min(28, (val[2] || 5) * 1.4)),
          data: points,
          itemStyle: { color: chartPalette.signalRain, opacity: 0.85 },
          label: {
            show: true,
            position: 'top',
            fontSize: 10,
            color: chartPalette.inkPrimary,
            formatter: (params: unknown) => {
              const p = params as { value: [number, number, number, string] };
              const [rain, spend, , label] = p.value;
              if (spend >= 25 || rain >= 3300) return label;
              return '';
            },
          },
        },
      ],
    };
  }, [rainfall_vs_spend, chartPalette]);

  const topRegion = regional_summary[0];
  const topThree = regional_summary.slice(0, 3);
  const topThreeShare = topThree.reduce((sum, r) => sum + r.national_spend_share_pct, 0);
  const hubs = rainfallByHub(rainfall_vs_spend);
  const wettestHub = hubs[0];
  const topSpendHub = [...hubs].sort((a, b) => b.spendPhp - a.spendPhp)[0];

  return (
    <section aria-labelledby="overview-heading" className="space-y-6">
      <div className="space-y-1">
        <h1
          id="overview-heading"
          className="font-editorial text-2xl sm:text-3xl font-semibold text-ink-primary"
        >
          Executive flood-control ledger
        </h1>
        <p className="text-sm text-ink-secondary max-w-3xl">
          Philippine DPWH flood-control projects completed from {totals.completion_window_start} to{' '}
          {totals.completion_window_end}, paired with PSA geographic codes and Open-Meteo daily
          rainfall. Unfinished projects are not in the source, which was last edited on{' '}
          {summary.source_last_edited ?? 'an unknown date'}.
        </p>
      </div>

      <StartHereBanner projectCount={totals.project_count} genericWorkTypePct={genericWorkTypePct} />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ledger-card p-5">
          <TermExplainer
            label="Total awarded contract cost"
            term="Silver layer projects"
            explanation="Cleaned and deduplicated DPWH records verified by 7 automated quality checks. Rows with broken math stop in Quarantine before reaching these totals."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ink-primary">
            {formatPhpCompact(totals.total_contract_cost_php)}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            Across {totals.project_count.toLocaleString()} completed projects under{' '}
            {totals.contract_count.toLocaleString()} contracts
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Top spending region"
            term="Regional spend share"
            explanation="Percentage of total national flood-control contract value awarded to projects reported in this Philippine administrative region."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-spend">
            {topRegion ? topRegion.region_key : 'N/A'}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            {topRegion
              ? `${formatPhpCompact(topRegion.total_contract_cost_php)} (${topRegion.national_spend_share_pct}% national share)`
              : 'No regional summary'}
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Contractor concentration (HHI)"
            term="HHI"
            explanation="Herfindahl-Hirschman Index measures market share concentration from 0 (many small firms) to 10,000 (one monopoly). Below 1,500 means no single firm dominates nationally."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-ink-primary">
            {totals.national_hhi.toFixed(2)}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            {totals.national_hhi < 1500
              ? 'Fragmented national contractor market (< 1,500)'
              : 'Concentrated contractor share (>= 1,500)'}
          </div>
        </div>

        <div className="ledger-card p-5">
          <TermExplainer
            label="Audit hygiene flags"
            term="ABC and PSGC flags"
            explanation="Under Philippine procurement law (RA 9184 and RA 12009), ABC is the legal maximum bid ceiling; overages of 1% or less are not counted here. PSGC flags mark rows whose reported province belongs to a different official region."
          />
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-danger-ink">
            {(totals.material_over_abc_count + totals.psgc_mismatch_count).toLocaleString()}
          </div>
          <div className="text-xs text-ink-muted mt-1">
            {totals.material_over_abc_count.toLocaleString()} more than 1% over budget,{' '}
            {totals.psgc_mismatch_count} region mismatches
          </div>
        </div>
      </div>

      <PhilippinesRegionalMap regionalSummary={regional_summary} chartPalette={chartPalette} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-ink-primary">
            Three regions hold {topThreeShare.toFixed(1)}% of all national flood-control spend
          </h2>
          <p className="text-xs text-ink-secondary mt-0.5 mb-3">
            <strong>So what:</strong> {topThree.map((r) => r.region_key).join(', ')} lead total contract
            value, so audits should start there and with per-project outliers.
          </p>
          <EChartBox
            option={regionalChartOption}
            height={330}
            ariaLabel="Horizontal bar chart of top 10 Philippine regions by flood-control contract spend in PHP billions"
          />
        </article>

        <article className="ledger-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink-primary">
              Higher annual rainfall does not mechanically predict higher regional funding
            </h2>
            <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-subtle text-ink-secondary">
              Observational · Non-causal
            </span>
          </div>
          <p className="text-xs text-ink-secondary mt-0.5 mb-3">
            <strong>Now what:</strong>{' '}
            {wettestHub &&
              `The wettest hub, ${wettestHub.region} (${Math.round(wettestHub.averageMm).toLocaleString()} mm/yr), received ${formatPhpCompact(wettestHub.spendPhp)}. The most funded, ${topSpendHub.region} (${Math.round(topSpendHub.averageMm).toLocaleString()} mm/yr), received ${formatPhpCompact(topSpendHub.spendPhp)}. `}
            Direct labels call out top-spend and peak-rain
            region-years; circle size shows days &gt;= 50 mm (PAGASA Yellow Advisory).
          </p>
          <EChartBox
            option={rainfallChartOption}
            height={330}
            ariaLabel="Scatter plot comparing annual regional precipitation in millimeters against flood-control spend in PHP billions"
          />
        </article>
      </div>

      {statsReport && statsReport.cost_mix_rate_by_jv && (
        <article className="ledger-card p-5 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink-primary">
              Inferential check: 2023-2024 mean project cost rose PHP{' '}
              {statsReport.cost_mix_rate_by_jv.total_delta.toFixed(2)}M, driven primarily by
              within-group rate shifts rather than JV mix alone
            </h2>
            <span className="px-2 py-0.5 rounded-full text-[11px] font-mono-tabular bg-subtle text-ink-secondary">
              Mix-rate decomposition + Bootstrap 95% CI
            </span>
          </div>
          <p className="text-xs text-ink-secondary">
            Rate effect:{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {statsReport.cost_mix_rate_by_jv.rate_effect >= 0 ? '+' : ''}
              {statsReport.cost_mix_rate_by_jv.rate_effect.toFixed(2)}M
            </strong>{' '}
            · Mix effect:{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {statsReport.cost_mix_rate_by_jv.mix_effect >= 0 ? '+' : ''}
              {statsReport.cost_mix_rate_by_jv.mix_effect.toFixed(2)}M
            </strong>{' '}
            · Interaction:{' '}
            <strong className="font-mono-tabular text-ink-primary">
              {statsReport.cost_mix_rate_by_jv.interaction_effect >= 0 ? '+' : ''}
              {statsReport.cost_mix_rate_by_jv.interaction_effect.toFixed(2)}M
            </strong>
            . {statsReport.causal_framing.guidance}
          </p>
        </article>
      )}

      <article className="ledger-card overflow-hidden">
        <div className="p-5 border-b border-hairline">
          <h2 className="text-sm font-semibold text-ink-primary">
            Top 12 contractors by awarded contract value
          </h2>
          <p className="text-xs text-ink-secondary mt-0.5">
            Cumulative national spend share and joint-venture indicators from governed dbt Gold{' '}
            <code className="font-mono-tabular">mart_contractor_concentration</code>.
          </p>
        </div>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Top 12 contractors table"
        >
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-subtle text-ink-secondary border-b border-hairline">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">
                  Contractor
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold">
                  Structure
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Projects
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Total spend
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Share
                </th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">
                  Cumulative
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-hairline">
              {top_contractors.slice(0, 12).map((c) => (
                <tr key={c.contractor_clean} className="hover:bg-subtle/60">
                  <td className="py-2.5 px-4 font-medium text-ink-primary">{c.contractor_clean}</td>
                  <td className="py-2.5 px-4">
                    <span className="inline-block px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-subtle text-ink-secondary">
                      {c.is_joint_venture ? 'Joint Venture' : 'Single Firm'}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">{c.project_count}</td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {formatPhpCompact(c.total_contract_cost_php)}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular">
                    {c.spend_share_pct.toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono-tabular text-spend">
                    {c.cumulative_spend_pct.toFixed(2)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
    </section>
  );
}
