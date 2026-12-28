import { useMemo } from 'react';
import type * as echarts from 'echarts';
import { EChartBox } from '../components/EChartBox';
import type { SummaryData } from '../types';
import { formatPhpCompact } from '../utils/format';

interface OverviewViewProps {
  summary: SummaryData;
}

export function OverviewView({ summary }: OverviewViewProps) {
  const { totals, regional_summary, top_contractors, rainfall_vs_spend } = summary;

  const regionalChartOption = useMemo<echarts.EChartsOption>(() => {
    const top10 = [...regional_summary].slice(0, 10).reverse();
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: '#FFFFFF',
        borderColor: '#E4E2DC',
        textStyle: { color: '#14171A', fontFamily: 'JetBrains Mono, monospace', fontSize: 12 },
      },
      grid: { left: 96, right: 28, top: 16, bottom: 32 },
      xAxis: {
        type: 'value',
        name: 'PHP Billions',
        nameLocation: 'middle',
        nameGap: 22,
        axisLabel: { color: '#4F565E', fontFamily: 'JetBrains Mono, monospace', fontSize: 11 },
        splitLine: { lineStyle: { color: '#E4E2DC', type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: top10.map((r) => r.region_key),
        axisLabel: { color: '#14171A', fontWeight: 500, fontSize: 12 },
        axisLine: { lineStyle: { color: '#E4E2DC' } },
      },
      series: [
        {
          name: 'Contract Cost (PHP B)',
          type: 'bar',
          barMaxWidth: 20,
          data: top10.map((r) => Number((r.total_contract_cost_php / 1e9).toFixed(2))),
          itemStyle: { color: '#1B5E9E', borderRadius: [0, 3, 3, 0] },
          label: {
            show: true,
            position: 'right',
            color: '#4F565E',
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
            formatter: '{c}B',
          },
        },
      ],
    };
  }, [regional_summary]);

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
        backgroundColor: '#FFFFFF',
        borderColor: '#E4E2DC',
        textStyle: { color: '#14171A', fontFamily: 'JetBrains Mono, monospace', fontSize: 12 },
        formatter: (params: unknown) => {
          const p = params as { value: [number, number, number, string] };
          const [rain, spend, heavy, label] = p.value;
          return `${label}<br/>Spend: PHP ${spend.toFixed(2)}B<br/>Rainfall: ${rain.toFixed(0)} mm<br/>Heavy rain days: ${heavy}`;
        },
      },
      grid: { left: 56, right: 24, top: 20, bottom: 42 },
      xAxis: {
        type: 'value',
        name: 'Annual Precipitation (mm)',
        nameLocation: 'middle',
        nameGap: 26,
        axisLabel: { color: '#4F565E', fontFamily: 'JetBrains Mono, monospace', fontSize: 11 },
        splitLine: { lineStyle: { color: '#E4E2DC', type: 'dashed' } },
      },
      yAxis: {
        type: 'value',
        name: 'Spend (PHP B)',
        axisLabel: { color: '#4F565E', fontFamily: 'JetBrains Mono, monospace', fontSize: 11 },
        splitLine: { lineStyle: { color: '#E4E2DC', type: 'dashed' } },
      },
      series: [
        {
          name: 'Region-Year',
          type: 'scatter',
          symbolSize: (val: number[]) => Math.max(10, Math.min(28, (val[2] || 5) * 1.4)),
          data: points,
          itemStyle: { color: '#0F766E', opacity: 0.82 },
        },
      ],
    };
  }, [rainfall_vs_spend]);

  const topRegion = regional_summary[0];

  return (
    <section aria-labelledby="overview-heading" className="space-y-6">
      <div className="space-y-1">
        <h1 id="overview-heading" className="font-editorial text-2xl sm:text-3xl font-semibold text-[#14171A]">
          Executive flood-control ledger
        </h1>
        <p className="text-sm text-[#4F565E] max-w-3xl">
          Verified public DPWH flood-control contracts ({totals.min_year ?? 'N/A'} to {totals.max_year ?? 'N/A'}),
          standardized against official PSA PSGC codes and joined to Open-Meteo historical rainfall.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Total awarded contract cost</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#14171A]">
            {formatPhpCompact(totals.total_contract_cost_php)}
          </div>
          <div className="text-xs text-[#697077] mt-1">
            Across {totals.project_count.toLocaleString()} validated Silver projects
          </div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Top spending region</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#1B5E9E]">
            {topRegion ? topRegion.region_key : 'N/A'}
          </div>
          <div className="text-xs text-[#697077] mt-1">
            {topRegion
              ? `${formatPhpCompact(topRegion.total_contract_cost_php)} (${topRegion.national_spend_share_pct}% national share)`
              : 'No regional summary'}
          </div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Contractor concentration (HHI)</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#14171A]">
            {totals.national_hhi.toFixed(2)}
          </div>
          <div className="text-xs text-[#697077] mt-1">
            {totals.national_hhi < 1500
              ? 'Fragmented national contractor market (< 1,500)'
              : 'Concentrated contractor share (>= 1,500)'}
          </div>
        </div>

        <div className="ledger-card p-5">
          <div className="text-xs font-medium text-[#4F565E]">Audit hygiene flags</div>
          <div className="font-mono-tabular text-2xl font-semibold mt-1 text-[#991B1B]">
            {(totals.cost_exceeds_abc_count + totals.psgc_mismatch_count).toLocaleString()}
          </div>
          <div className="text-xs text-[#697077] mt-1">
            {totals.cost_exceeds_abc_count.toLocaleString()} over ABC, {totals.psgc_mismatch_count} PSGC mismatches
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-[#14171A]">
            Top 10 regions by flood-control contract spend
          </h2>
          <p className="text-xs text-[#4F565E] mt-0.5 mb-3">
            Region III leads national flood-control allocations, followed by NCR and Region V.
          </p>
          <EChartBox
            option={regionalChartOption}
            height={320}
            ariaLabel="Horizontal bar chart of top 10 Philippine regions by flood-control contract spend in PHP billions"
          />
        </article>

        <article className="ledger-card p-5">
          <h2 className="text-sm font-semibold text-[#14171A]">
            Annual rainfall vs regional flood-control spend
          </h2>
          <p className="text-xs text-[#4F565E] mt-0.5 mb-3">
            Circle size encodes heavy-rain days (&gt;= 50 mm) across 8 Open-Meteo regional hubs (2021 to 2024).
          </p>
          <EChartBox
            option={rainfallChartOption}
            height={320}
            ariaLabel="Scatter plot comparing annual regional precipitation in millimeters against flood-control spend in PHP billions"
          />
        </article>
      </div>

      <article className="ledger-card overflow-hidden">
        <div className="p-5 border-b border-[#E4E2DC]">
          <h2 className="text-sm font-semibold text-[#14171A]">
            Top 12 contractors by awarded contract value
          </h2>
          <p className="text-xs text-[#4F565E] mt-0.5">
            Cumulative national spend share and joint-venture indicators from Gold `v_kpi_contractor_concentration`.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-[13px]">
            <thead className="bg-[#F2F0EC] text-[#4F565E] border-b border-[#E4E2DC]">
              <tr>
                <th scope="col" className="py-2.5 px-4 font-semibold">Contractor</th>
                <th scope="col" className="py-2.5 px-4 font-semibold">Structure</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Projects</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Total spend</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Share</th>
                <th scope="col" className="py-2.5 px-4 font-semibold text-right">Cumulative</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E4E2DC]">
              {top_contractors.slice(0, 12).map((c) => (
                <tr key={c.contractor_clean} className="hover:bg-[#F8F7F4]">
                  <td className="py-2.5 px-4 font-medium text-[#14171A]">{c.contractor_clean}</td>
                  <td className="py-2.5 px-4">
                    <span className="inline-block px-2 py-0.5 rounded-full text-[11px] uppercase tracking-wider font-medium bg-[#F2F0EC] text-[#4F565E]">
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
                  <td className="py-2.5 px-4 text-right font-mono-tabular text-[#1B5E9E]">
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
