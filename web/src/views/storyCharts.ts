import type * as echarts from 'echarts';
import type { ChartPalette } from '../hooks/useTheme';
import type { EdaReport, SummaryData } from '../types';
import { formatClassLabel, formatMonth } from '../utils/format';

export type ChapterId = 'ch1' | 'ch2' | 'ch3' | 'ch4' | 'ch5' | 'ch6';

export type ChapterSubViewMap = {
  ch1: 'coverage';
  ch2: 'dates' | 'psgc' | 'fanout';
  ch3: 'cost' | 'abc';
  ch4: 'schedule';
  ch5: 'hhi' | 'jv';
  ch6: 'triage' | 'rain';
};

export interface StoryChartSpec {
  title: string;
  subtitle: string;
  ariaLabel: string;
  option: echarts.EChartsOption;
}

const isBarmm = (region: string) => region.includes('Bangsamoro');

export function barmmMismatchCount(eda: EdaReport): number {
  return eda.psgc_mismatch_patterns
    .filter((p) => isBarmm(p.expected_psgc_region))
    .reduce((sum, p) => sum + p.count, 0);
}

export function regionIvbMismatchCount(eda: EdaReport): number {
  return eda.psgc_mismatch_patterns
    .filter((p) => p.reported_region === 'Region IV-B' && !isBarmm(p.expected_psgc_region))
    .reduce((sum, p) => sum + p.count, 0);
}

function baseTooltip(palette: ChartPalette): echarts.TooltipComponentOption {
  return {
    backgroundColor: palette.surfaceCard,
    borderColor: palette.borderHairline,
    borderWidth: 1,
    textStyle: {
      color: palette.inkPrimary,
      fontFamily: 'JetBrains Mono, monospace',
      fontSize: 12,
    },
  };
}

export function buildStoryChart(
  chapter: ChapterId,
  subView: string,
  eda: EdaReport,
  summary: SummaryData,
  palette: ChartPalette
): StoryChartSpec {
  if (chapter === 'ch1') {
    const years = eda.coverage.by_year;
    return {
      title: `Projects by infrastructure year (${eda.inventory.min_year}-${eda.inventory.max_year})`,
      subtitle:
        `Only projects completed ${formatMonth(eda.coverage.completion_window_start)} to ${formatMonth(eda.coverage.completion_window_end)} are listed, so early and recent years are incomplete.`,
      ariaLabel:
        `Bar chart of flood-control project counts from ${eda.inventory.min_year} to ${eda.inventory.max_year}, marking ${years.filter((y) => y.is_partial_coverage).map((y) => y.infra_year).join(', ') || 'no year'} as mostly outside the completion window`,
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: unknown) => {
            const list = params as { dataIndex: number }[];
            const row = years[list[0]?.dataIndex ?? 0];
            if (!row) return '';
            const tag = row.is_partial_coverage ? 'Mostly outside the completion window' : 'Main years';
            return [
              `${row.infra_year} (${tag})`,
              `Projects: ${row.project_count.toLocaleString()} (${row.share_of_projects_pct.toFixed(2)}%)`,
              `Total spend: PHP ${row.spend_php_b.toFixed(2)}B`,
            ].join('<br/>');
          },
        },
        grid: { left: 56, right: 20, top: 28, bottom: 48, containLabel: true },
        xAxis: {
          type: 'category',
          name: 'Infrastructure Year',
          nameLocation: 'middle',
          nameGap: 30,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          data: years.map((r) => (r.is_partial_coverage ? `${r.infra_year}\n(Partial)` : String(r.infra_year))),
          axisLabel: { color: palette.inkPrimary, fontSize: 11, interval: 0 },
          axisLine: { lineStyle: { color: palette.borderHairline } },
        },
        yAxis: {
          type: 'value',
          name: 'Projects',
          nameLocation: 'middle',
          nameRotate: 90,
          nameGap: 44,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          axisLine: { lineStyle: { color: palette.borderHairline } },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        series: [
          {
            name: 'Projects',
            type: 'bar',
            barMaxWidth: 38,
            data: years.map((r) => ({
              value: r.project_count,
              itemStyle: {
                color: r.is_partial_coverage ? palette.signalWarnInk : palette.signalSpend,
                borderRadius: [3, 3, 0, 0],
              },
            })),
            label: {
              show: true,
              position: 'top',
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 10,
              formatter: (p: unknown) => {
                const idx = (p as { dataIndex: number }).dataIndex;
                const row = years[idx];
                return row ? row.project_count.toLocaleString() : '';
              },
            },
          },
        ],
      },
    };
  }

  if (chapter === 'ch2') {
    if (subView === 'psgc') {
      const patterns = [...eda.psgc_mismatch_patterns].slice(0, 8).reverse();
      return {
        title: 'PSGC province-region mismatches (top patterns)',
        subtitle:
          `${barmmMismatchCount(eda)} rows list a BARMM province under another region, and ${regionIvbMismatchCount(eda)} Region IV-B rows name a province that belongs elsewhere.`,
        ariaLabel:
          'Horizontal bar chart of top reported region versus expected PSA PSGC region mismatch patterns',
        option: {
          tooltip: {
            ...baseTooltip(palette),
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
          },
          grid: { left: 16, right: 36, top: 16, bottom: 42, containLabel: true },
          xAxis: {
            type: 'value',
            name: 'Mismatched projects',
            nameLocation: 'middle',
            nameGap: 26,
            nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
            axisLabel: {
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 11,
            },
            splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
          },
          yAxis: {
            type: 'category',
            data: patterns.map((p) => {
              const exp = isBarmm(p.expected_psgc_region)
                ? 'BARMM'
                : p.expected_psgc_region;
              return `${p.reported_region} -> ${exp}`;
            }),
            axisLabel: { color: palette.inkPrimary, fontSize: 11 },
            axisLine: { lineStyle: { color: palette.borderHairline } },
          },
          series: [
            {
              name: 'Rows',
              type: 'bar',
              barMaxWidth: 20,
              data: patterns.map((p) => p.count),
              itemStyle: { color: palette.signalWarnInk, borderRadius: [0, 3, 3, 0] },
              label: {
                show: true,
                position: 'right',
                color: palette.inkSecondary,
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: 11,
              },
            },
          ],
        },
      };
    }

    if (subView === 'fanout' && eda.fanout_proof) {
      const fp = eda.fanout_proof;
      return {
        title: `Join fan-out trap: ${fp.region_key} (${fp.infra_year})`,
        subtitle: `Joining projects straight to daily weather inflates spend ${fp.inflation_multiplier}x (PHP ${fp.true_spend_php_b.toFixed(2)}B to PHP ${(fp.naive_spend_php_b / 1000).toFixed(2)}T).`,
        ariaLabel: `Bar chart comparing true ${fp.region_key} ${fp.infra_year} spend of PHP ${fp.true_spend_php_b.toFixed(2)} billion against naive daily weather join inflation of PHP ${fp.naive_spend_php_b.toFixed(2)} billion`,
        option: {
          tooltip: {
            ...baseTooltip(palette),
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            formatter: (params: unknown) => {
              const item = (params as { dataIndex: number }[])[0];
              if (!item) return '';
              if (item.dataIndex === 0) {
                return `Pre-aggregated grain<br/>Rows: ${fp.true_rows.toLocaleString()}<br/>Spend: PHP ${fp.true_spend_php_b.toFixed(2)}B`;
              }
              return `Naive daily weather join (${fp.inflation_multiplier}x fan-out)<br/>Rows: ${fp.naive_joined_rows.toLocaleString()}<br/>Inflated spend: PHP ${fp.naive_spend_php_b.toLocaleString()}B`;
            },
          },
          grid: { left: 56, right: 24, top: 28, bottom: 44, containLabel: true },
          xAxis: {
            type: 'category',
            data: ['Pre-aggregated\n(Correct grain)', `Naive daily join\n(${fp.inflation_multiplier}x fan-out)`],
            axisLabel: { color: palette.inkPrimary, fontSize: 11 },
            axisLine: { lineStyle: { color: palette.borderHairline } },
          },
          yAxis: {
            type: 'log',
            name: 'Reported Spend (PHP B, log scale)',
            nameLocation: 'middle',
            nameRotate: 90,
            nameGap: 48,
            nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
            axisLabel: {
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 11,
            },
            splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
          },
          series: [
            {
              type: 'bar',
              barMaxWidth: 64,
              data: [
                {
                  value: fp.true_spend_php_b,
                  itemStyle: { color: palette.signalOkInk, borderRadius: [3, 3, 0, 0] },
                  label: {
                    show: true,
                    position: 'top',
                    color: palette.inkPrimary,
                    fontFamily: 'JetBrains Mono, monospace',
                    fontSize: 11,
                    formatter: `PHP ${fp.true_spend_php_b.toFixed(2)}B`,
                  },
                },
                {
                  value: fp.naive_spend_php_b,
                  itemStyle: { color: palette.signalDangerInk, borderRadius: [3, 3, 0, 0] },
                  label: {
                    show: true,
                    position: 'top',
                    color: palette.signalDangerInk,
                    fontFamily: 'JetBrains Mono, monospace',
                    fontSize: 11,
                    formatter: `PHP ${(fp.naive_spend_php_b / 1000).toFixed(2)}T`,
                  },
                },
              ],
            },
          ],
        },
      };
    }

    const dates = eda.inventory.date_format_mix;
    const labels = dates.map((d) => {
      if (d.column === 'start_date_raw') return 'StartDate';
      if (d.column === 'completion_date_original_raw') return 'CompletionOriginal';
      return 'CompletionActual';
    });
    return {
      title: 'Three incompatible date formats in every raw row',
      subtitle:
        'StartDate uses US MM/DD/YYYY, CompletionOriginal uses 13-digit Unix ms, and CompletionActual uses ISO YYYY-MM-DD.',
      ariaLabel:
        `Stacked bar chart of date formats in each column: ${dates.map((d, i) => `${labels[i]} has ${d.us_mm_dd_yyyy.toLocaleString()} US dates, ${d.unix_epoch_ms.toLocaleString()} Unix timestamps, ${d.iso_yyyy_mm_dd.toLocaleString()} ISO dates, and ${d.blank_null.toLocaleString()} blanks`).join('; ')}`,
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
        },
        legend: {
          bottom: 0,
          textStyle: { color: palette.inkSecondary, fontSize: 11 },
        },
        grid: { left: 20, right: 24, top: 18, bottom: 52, containLabel: true },
        xAxis: {
          type: 'value',
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        yAxis: {
          type: 'category',
          data: labels,
          axisLabel: { color: palette.inkPrimary, fontSize: 11, fontWeight: 500 },
          axisLine: { lineStyle: { color: palette.borderHairline } },
        },
        series: [
          {
            name: 'US MM/DD/YYYY',
            type: 'bar',
            stack: 'fmt',
            barMaxWidth: 28,
            data: dates.map((d) => d.us_mm_dd_yyyy),
            itemStyle: { color: palette.signalSpend },
          },
          {
            name: 'Unix ms (13-digit)',
            type: 'bar',
            stack: 'fmt',
            barMaxWidth: 28,
            data: dates.map((d) => d.unix_epoch_ms),
            itemStyle: { color: palette.signalWarnInk },
          },
          {
            name: 'ISO YYYY-MM-DD',
            type: 'bar',
            stack: 'fmt',
            barMaxWidth: 28,
            data: dates.map((d) => d.iso_yyyy_mm_dd),
            itemStyle: { color: palette.signalRain },
          },
          {
            name: 'Blank / Null',
            type: 'bar',
            stack: 'fmt',
            barMaxWidth: 28,
            data: dates.map((d) => d.blank_null),
            itemStyle: { color: palette.signalDangerInk },
          },
        ],
      },
    };
  }

  if (chapter === 'ch3') {
    if (subView === 'abc') {
      const buckets = eda.budget_variance.buckets;
      return {
        title: 'Awarded cost vs legal ABC ceiling',
        subtitle: `${eda.budget_variance.exact_equal_abc_count.toLocaleString()} match ABC to the centavo; ${eda.budget_variance.over_abc_total_count} exceed ABC (${eda.budget_variance.over_abc_rounding_only_count} rounding-only vs ${buckets.find((b) => b.label === 'Over ABC (> +1%)')?.count ?? 0} over +1%).`,
        ariaLabel:
          'Bar chart of budget variance buckets comparing awarded contract cost against Approved Budget for the Contract',
        option: {
          tooltip: {
            ...baseTooltip(palette),
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
            formatter: (params: unknown) => {
              const idx = (params as { dataIndex: number }[])[0]?.dataIndex ?? 0;
              const b = buckets[idx];
              if (!b) return '';
              return `${b.label}<br/>Projects: ${b.count.toLocaleString()} (${b.pct.toFixed(2)}%)<br/>Spend: PHP ${(b.spend_php_b ?? 0).toFixed(2)}B`;
            },
          },
          grid: { left: 54, right: 20, top: 26, bottom: 64, containLabel: true },
          xAxis: {
            type: 'category',
            data: buckets.map((b) => b.label.replace(' (<= ABC)', '\n(<= ABC)').replace(' (', '\n(')),
            axisLabel: { color: palette.inkPrimary, fontSize: 10, interval: 0 },
            axisLine: { lineStyle: { color: palette.borderHairline } },
          },
          yAxis: {
            type: 'value',
            name: 'Projects',
            nameLocation: 'middle',
            nameRotate: 90,
            nameGap: 44,
            nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
            axisLabel: {
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 11,
            },
            splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
          },
          series: [
            {
              type: 'bar',
              barMaxWidth: 38,
              data: buckets.map((b) => ({
                value: b.count,
                itemStyle: {
                  color: b.label.startsWith('Over ABC')
                    ? palette.signalDangerInk
                    : palette.signalSpend,
                  borderRadius: [3, 3, 0, 0],
                },
              })),
              label: {
                show: true,
                position: 'top',
                color: palette.inkSecondary,
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: 10,
              },
            },
          ],
        },
      };
    }

    const buckets = eda.cost_distribution.buckets;
    return {
      title: 'Bimodal contract cost distribution (PHP Millions)',
      subtitle: `Two sharp spending peaks: 25M-50M (${buckets[2]?.count.toLocaleString() ?? 0} rows) and 75M-100M (${buckets[4]?.count.toLocaleString() ?? 0} rows, PHP ${buckets[4]?.spend_php_b?.toFixed(2) ?? '0'}B).`,
      ariaLabel:
        'Histogram of flood-control contract costs across seven PHP million brackets showing two peaks at 25M to 50M and 75M to 100M',
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: unknown) => {
            const idx = (params as { dataIndex: number }[])[0]?.dataIndex ?? 0;
            const b = buckets[idx];
            if (!b) return '';
            return `PHP ${b.label}<br/>Projects: ${b.count.toLocaleString()} (${b.pct.toFixed(2)}%)<br/>Spend: PHP ${(b.spend_php_b ?? 0).toFixed(2)}B`;
          },
        },
        grid: { left: 54, right: 20, top: 26, bottom: 48, containLabel: true },
        xAxis: {
          type: 'category',
          name: 'Contract Cost Bracket (PHP)',
          nameLocation: 'middle',
          nameGap: 30,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          data: buckets.map((b) => b.label),
          axisLabel: { color: palette.inkPrimary, fontSize: 11, interval: 0 },
          axisLine: { lineStyle: { color: palette.borderHairline } },
        },
        yAxis: {
          type: 'value',
          name: 'Projects',
          nameLocation: 'middle',
          nameRotate: 90,
          nameGap: 44,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        series: [
          {
            type: 'bar',
            barMaxWidth: 40,
            data: buckets.map((b) => ({
              value: b.count,
              itemStyle: {
                color:
                  b.label === '25M-50M' || b.label === '75M-100M'
                    ? palette.signalSpend
                    : palette.inkMuted,
                borderRadius: [3, 3, 0, 0],
              },
            })),
            label: {
              show: true,
              position: 'top',
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 10,
            },
          },
        ],
      },
    };
  }

  if (chapter === 'ch4') {
    const buckets = eda.schedule_variance.buckets.filter((b) => b.label !== 'Missing target date');
    return {
      title: 'Actual vs original target completion schedule',
      subtitle: `${eda.schedule_variance.late_count.toLocaleString()} finished late (${eda.schedule_variance.late_pct.toFixed(2)}%); ${eda.schedule_variance.over_30d_count.toLocaleString()} by more than 30 days.`,
      ariaLabel:
        `Bar chart of schedule variance buckets from more than 30 days early to more than 180 days late across ${eda.schedule_variance.dated_count.toLocaleString()} dated projects`,
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: unknown) => {
            const idx = (params as { dataIndex: number }[])[0]?.dataIndex ?? 0;
            const b = buckets[idx];
            if (!b) return '';
            return `${b.label}<br/>Projects: ${b.count.toLocaleString()} (${b.pct.toFixed(2)}%)<br/>Spend: PHP ${(b.spend_php_b ?? 0).toFixed(2)}B`;
          },
        },
        grid: { left: 56, right: 20, top: 26, bottom: 56, containLabel: true },
        xAxis: {
          type: 'category',
          data: buckets.map((b) => b.label.replace(' (', '\n(')),
          axisLabel: { color: palette.inkPrimary, fontSize: 10, interval: 0 },
          axisLine: { lineStyle: { color: palette.borderHairline } },
        },
        yAxis: {
          type: 'value',
          name: 'Projects',
          nameLocation: 'middle',
          nameRotate: 90,
          nameGap: 44,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        series: [
          {
            type: 'bar',
            barMaxWidth: 40,
            data: buckets.map((b) => ({
              value: b.count,
              itemStyle: {
                color: b.label.includes('> 180d')
                  ? palette.signalDangerInk
                  : b.label.startsWith('Late')
                    ? palette.signalWarnInk
                    : palette.signalRain,
                borderRadius: [3, 3, 0, 0],
              },
            })),
            label: {
              show: true,
              position: 'top',
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 10,
            },
          },
        ],
      },
    };
  }

  if (chapter === 'ch5') {
    if (subView === 'jv') {
      const jvs = eda.joint_ventures;
      return {
        title: 'Joint Venture vs Solo Contractor contract size',
        subtitle:
          jvs.map((j) => `${j.group}: median PHP ${j.median_cost_php_m.toFixed(2)}M across ${j.project_count.toLocaleString()} projects`).join('. ') + '.',
        ariaLabel:
          'Grouped bar chart comparing median and mean contract sizes in PHP millions between Joint Ventures and Solo Contractors',
        option: {
          tooltip: {
            ...baseTooltip(palette),
            trigger: 'axis',
            axisPointer: { type: 'shadow' },
          },
          legend: {
            bottom: 0,
            textStyle: { color: palette.inkSecondary, fontSize: 11 },
          },
          grid: { left: 56, right: 20, top: 24, bottom: 52, containLabel: true },
          xAxis: {
            type: 'category',
            data: jvs.map((j) => `${j.group}\n(${j.project_count.toLocaleString()} rows)`),
            axisLabel: { color: palette.inkPrimary, fontSize: 11 },
            axisLine: { lineStyle: { color: palette.borderHairline } },
          },
          yAxis: {
            type: 'value',
            name: 'Contract Size (PHP M)',
            nameLocation: 'middle',
            nameRotate: 90,
            nameGap: 44,
            nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
            axisLabel: {
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 11,
            },
            splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
          },
          series: [
            {
              name: 'Median (PHP M)',
              type: 'bar',
              barMaxWidth: 36,
              data: jvs.map((j) => j.median_cost_php_m),
              itemStyle: { color: palette.signalSpend, borderRadius: [3, 3, 0, 0] },
              label: {
                show: true,
                position: 'top',
                color: palette.inkPrimary,
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: 11,
                formatter: '{c}M',
              },
            },
            {
              name: 'Mean (PHP M)',
              type: 'bar',
              barMaxWidth: 36,
              data: jvs.map((j) => j.mean_cost_php_m),
              itemStyle: { color: palette.signalRain, borderRadius: [3, 3, 0, 0] },
              label: {
                show: true,
                position: 'top',
                color: palette.inkSecondary,
                fontFamily: 'JetBrains Mono, monospace',
                fontSize: 11,
                formatter: '{c}M',
              },
            },
          ],
        },
      };
    }

    const provs = [...eda.local_hhi_top_provinces].slice(0, 12).reverse();
    return {
      title: `Top 12 local province HHI (vs national HHI ${eda.national_hhi.toFixed(2)})`,
      subtitle: `Provinces with >= ${eda.local_hhi_min_projects} projects: ${provs.filter((p) => p.local_hhi >= 2500).length} cross 2,500 (highly concentrated) despite low national HHI.`,
      ariaLabel:
        'Horizontal bar chart of top 12 Philippine provinces by local contractor HHI, with reference thresholds at 1,500 and 2,500',
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: unknown) => {
            const idx = (params as { dataIndex: number }[])[0]?.dataIndex ?? 0;
            const p = provs[idx];
            if (!p) return '';
            return [
              `${p.province} (${p.region_key})`,
              `Local HHI: ${p.local_hhi.toFixed(1)} (${p.concentration_tier})`,
              `Top firm share: ${p.top_contractor_share_pct.toFixed(1)}%`,
              `Projects: ${p.project_count} · Unique firms: ${p.unique_contractors}`,
              `Spend: PHP ${p.spend_php_b.toFixed(2)}B`,
            ].join('<br/>');
          },
        },
        grid: { left: 16, right: 48, top: 24, bottom: 42, containLabel: true },
        xAxis: {
          type: 'value',
          name: 'Local HHI (0 to 10,000)',
          nameLocation: 'middle',
          nameGap: 26,
          max: (range: { max: number }) => Math.max(3000, Math.ceil((range.max * 1.1) / 100) * 100),
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        yAxis: {
          type: 'category',
          data: provs.map((p) => p.province),
          axisLabel: { color: palette.inkPrimary, fontSize: 10 },
          axisLine: { lineStyle: { color: palette.borderHairline } },
        },
        series: [
          {
            name: 'Local HHI',
            type: 'bar',
            barMaxWidth: 18,
            data: provs.map((p) => ({
              value: p.local_hhi,
              itemStyle: {
                color: p.local_hhi >= 2500 ? palette.signalDangerInk : palette.signalWarnInk,
                borderRadius: [0, 3, 3, 0],
              },
            })),
            label: {
              show: true,
              position: 'right',
              color: palette.inkSecondary,
              fontFamily: 'JetBrains Mono, monospace',
              fontSize: 10,
              formatter: '{c}',
            },
            markLine: {
              symbol: 'none',
              silent: true,
              lineStyle: { type: 'dashed', color: palette.inkSecondary, width: 1 },
              label: { color: palette.inkSecondary, fontSize: 10, formatter: '{b}' },
              data: [
                { xAxis: 1500, name: '1,500' },
                { xAxis: 2500, name: '2,500' },
              ],
            },
          },
        ],
      },
    };
  }

  // Chapter 6: full-ledger AI triage or 8-hub Rain vs Spend
  if (subView === 'rain') {
    const points = summary.rainfall_vs_spend.map((row) => ({
      value: [
        row.annual_precipitation_mm,
        Number((row.total_contract_cost_php / 1e9).toFixed(2)),
        row.heavy_rain_days,
        `${row.region_key} (${row.infra_year})`,
      ],
    }));

    return {
      title: 'Annual rainfall vs regional flood-control spend (8 hubs)',
      subtitle:
        'Circle size marks heavy-rain days >= 50 mm (PAGASA Yellow Advisory). Low-lying basins like Region III receive higher spend than wetter hubs.',
      ariaLabel:
        'Scatter plot comparing annual regional rainfall in millimeters against flood-control spend in PHP billions across 8 hubs',
      option: {
        tooltip: {
          ...baseTooltip(palette),
          trigger: 'item',
          formatter: (params: unknown) => {
            const p = params as { value: [number, number, number, string] };
            const [rain, spend, heavy, label] = p.value;
            return `${label}<br/>Spend: PHP ${spend.toFixed(2)}B<br/>Rainfall: ${rain.toFixed(0)} mm<br/>Heavy rain days (>= 50 mm): ${heavy}`;
          },
        },
        grid: { left: 60, right: 20, top: 22, bottom: 48, containLabel: true },
        xAxis: {
          type: 'value',
          name: 'Annual Precipitation (mm)',
          nameLocation: 'middle',
          nameGap: 28,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        yAxis: {
          type: 'value',
          name: 'Spend (PHP B)',
          nameLocation: 'middle',
          nameRotate: 90,
          nameGap: 44,
          nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
          axisLabel: {
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
          },
          splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
        },
        series: [
          {
            name: 'Region-Year',
            type: 'scatter',
            symbolSize: (val: number[]) => Math.max(10, Math.min(26, (val[2] || 5) * 1.4)),
            data: points,
            itemStyle: { color: palette.signalRain, opacity: 0.85 },
          },
        ],
      },
    };
  }

  const classes = [...eda.full_ledger_triage.classes].reverse();
  return {
    title: `Full-ledger 6-class AI triage across ${eda.full_ledger_triage.total_projects.toLocaleString()} projects`,
    subtitle: `${eda.full_ledger_triage.escalated_count.toLocaleString()} (${eda.full_ledger_triage.escalated_pct.toFixed(2)}%) escalate to humans instead of guessing on vague titles.`,
    ariaLabel:
      `Horizontal bar chart showing all ${eda.full_ledger_triage.total_projects.toLocaleString()} projects classified across 6 flood-control categories, including ${(classes.find((c) => c.predicted_class === 'multi_scope_unclear')?.project_count ?? 0).toLocaleString()} multi-scope unclear projects routed to human review`,
    option: {
      tooltip: {
        ...baseTooltip(palette),
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params: unknown) => {
          const idx = (params as { dataIndex: number }[])[0]?.dataIndex ?? 0;
          const row = classes[idx];
          if (!row) return '';
          return [
            formatClassLabel(row.predicted_class),
            `Projects: ${row.project_count.toLocaleString()} (${row.project_share_pct.toFixed(2)}%)`,
            `Spend: PHP ${row.spend_php_b.toFixed(2)}B`,
          ].join('<br/>');
        },
      },
      grid: { left: 16, right: 54, top: 18, bottom: 42, containLabel: true },
      xAxis: {
        type: 'value',
        name: 'Projects',
        nameLocation: 'middle',
        nameGap: 26,
        nameTextStyle: { color: palette.inkSecondary, fontSize: 11 },
        axisLabel: {
          color: palette.inkSecondary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 11,
        },
        splitLine: { lineStyle: { color: palette.borderHairline, type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: classes.map((c) =>
          c.predicted_class === 'multi_scope_unclear'
            ? 'Unclear (Escalated)'
            : formatClassLabel(c.predicted_class)
        ),
        axisLabel: { color: palette.inkPrimary, fontSize: 11 },
        axisLine: { lineStyle: { color: palette.borderHairline } },
      },
      series: [
        {
          type: 'bar',
          barMaxWidth: 22,
          data: classes.map((c) => ({
            value: c.project_count,
            itemStyle: {
              color:
                c.predicted_class === 'multi_scope_unclear'
                  ? palette.signalWarnInk
                  : palette.signalSpend,
              borderRadius: [0, 3, 3, 0],
            },
          })),
          label: {
            show: true,
            position: 'right',
            color: palette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 11,
            formatter: (p: unknown) => {
              const idx = (p as { dataIndex: number }).dataIndex;
              const row = classes[idx];
              return row ? row.project_count.toLocaleString() : '';
            },
          },
        },
      ],
    },
  };
}
