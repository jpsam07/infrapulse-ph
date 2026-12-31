import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type * as echarts from 'echarts';
import { EChartBox } from './EChartBox';
import type { ChartPalette } from '../hooks/useTheme';
import type { RegionalSummaryRow } from '../types';

type MapMetricKey = 'avg_cost_m' | 'spend_share_pct' | 'psgc_mismatch_pct';
type ClassificationMode = 'quantile' | 'equal_interval';

interface PhilippinesRegionalMapProps {
  regionalSummary: RegionalSummaryRow[];
  chartPalette: ChartPalette;
}

const METRIC_META: Record<
  MapMetricKey,
  { label: string; unit: string; extract: (r: RegionalSummaryRow) => number; format: (v: number) => string }
> = {
  avg_cost_m: {
    label: 'Avg spend per project (PHP M)',
    unit: 'PHP M',
    extract: (r) => Number((r.avg_contract_cost_php / 1e6).toFixed(2)),
    format: (v) => `PHP ${v.toFixed(1)}M`,
  },
  spend_share_pct: {
    label: 'National spend share (%)',
    unit: '%',
    extract: (r) => r.national_spend_share_pct,
    format: (v) => `${v.toFixed(2)}%`,
  },
  psgc_mismatch_pct: {
    label: 'PSGC mismatch rate (%)',
    unit: '%',
    extract: (r) => r.psgc_mismatch_pct,
    format: (v) => `${v.toFixed(2)}%`,
  },
};

const NO_DATA_FILL = '#9CA3AF';
const CHOROPLETH_RAMP = ['#DCE8F2', '#9EC5E6', '#5A9BD4', '#1E6FA8', '#0D436B'];

function computeBreaks(values: number[], mode: ClassificationMode): number[] {
  if (values.length === 0) return [0, 1, 2, 3, 4];
  const sorted = [...values].sort((a, b) => a - b);
  if (mode === 'equal_interval') {
    const min = sorted[0];
    const max = sorted[sorted.length - 1];
    const step = (max - min) / 5 || 1;
    return [min + step, min + 2 * step, min + 3 * step, min + 4 * step];
  }
  const q = (p: number) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))];
  return [q(0.2), q(0.4), q(0.6), q(0.8)];
}

function colorForValue(val: number, breaks: number[]): string {
  for (let i = 0; i < breaks.length; i += 1) {
    if (val <= breaks[i]) return CHOROPLETH_RAMP[i];
  }
  return CHOROPLETH_RAMP[CHOROPLETH_RAMP.length - 1];
}

export function PhilippinesRegionalMap({
  regionalSummary,
  chartPalette,
}: PhilippinesRegionalMapProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const geoLayerRef = useRef<L.GeoJSON | null>(null);
  const hasFitRef = useRef(false);

  const [metric, setMetric] = useState<MapMetricKey>('avg_cost_m');
  const [classification, setClassification] = useState<ClassificationMode>('quantile');
  const [geojson, setGeojson] = useState<GeoJSON.FeatureCollection | null>(null);
  const [selectedRegion, setSelectedRegion] = useState<string | null>('NCR');

  useEffect(() => {
    let cancelled = false;
    fetch('./geo/ph_regions.geojson')
      .then((res) => (res.ok ? res.json() : null))
      .then((data: GeoJSON.FeatureCollection | null) => {
        if (!cancelled && data) setGeojson(data);
      })
      .catch(() => {
        // Offline fallback handled gracefully
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const meta = METRIC_META[metric];

  const byRegion = useMemo(() => {
    const map = new Map<string, RegionalSummaryRow>();
    regionalSummary.forEach((r) => map.set(r.region_key, r));
    return map;
  }, [regionalSummary]);

  const breaks = useMemo(() => {
    const vals = regionalSummary.map(meta.extract);
    return computeBreaks(vals, classification);
  }, [regionalSummary, meta, classification]);

  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;
    const map = L.map(mapContainerRef.current, {
      center: [12.5, 122.3],
      zoom: 5,
      minZoom: 4,
      maxZoom: 8,
      zoomSnap: 0.25,
      zoomControl: true,
      attributionControl: false,
      scrollWheelZoom: false,
    });
    mapInstanceRef.current = map;
    return () => {
      map.remove();
      mapInstanceRef.current = null;
      hasFitRef.current = false;
    };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !geojson) return;

    if (geoLayerRef.current) {
      geoLayerRef.current.remove();
      geoLayerRef.current = null;
    }

    const layer = L.geoJSON(geojson, {
      style: (feature) => {
        const regKey = String(feature?.properties?.region_key ?? '');
        const row = byRegion.get(regKey);
        const isSelected = regKey === selectedRegion;
        return {
          fillColor: row ? colorForValue(meta.extract(row), breaks) : NO_DATA_FILL,
          weight: isSelected ? 2.5 : 0.75,
          opacity: 1,
          color: isSelected ? chartPalette.signalDangerInk : chartPalette.inkSecondary,
          fillOpacity: row ? 1 : 0.35,
        };
      },
      onEachFeature: (feature, featureLayer) => {
        const regKey = String(feature.properties?.region_key ?? '');
        const regName = String(feature.properties?.name ?? regKey);
        const row = byRegion.get(regKey);
        featureLayer.bindTooltip(
          row
            ? `<strong>${regKey}</strong> (${regName})<br/>${meta.label}: ${meta.format(meta.extract(row))}<br/>Projects: ${row.project_count.toLocaleString()}`
            : `<strong>${regKey}</strong> (${regName})<br/>No projects filed under this region`,
          { sticky: true }
        );
        if (row) featureLayer.on('click', () => setSelectedRegion(regKey));
      },
    }).addTo(map);

    geoLayerRef.current = layer;
    if (!hasFitRef.current) {
      map.fitBounds(layer.getBounds(), { padding: [8, 8] });
      hasFitRef.current = true;
    }
  }, [geojson, byRegion, meta, breaks, selectedRegion, chartPalette]);

  const pairedBarOption = useMemo<echarts.EChartsOption>(() => {
    const sorted = [...regionalSummary]
      .sort((a, b) => meta.extract(b) - meta.extract(a))
      .reverse();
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
      grid: { left: 82, right: 54, top: 8, bottom: 32, containLabel: true },
      xAxis: {
        type: 'value',
        min: 0,
        name: meta.unit,
        nameLocation: 'middle',
        nameGap: 20,
        nameTextStyle: { color: chartPalette.inkSecondary, fontSize: 11 },
        axisLabel: {
          color: chartPalette.inkSecondary,
          fontFamily: 'JetBrains Mono, monospace',
          fontSize: 10,
        },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
        splitLine: { lineStyle: { color: chartPalette.borderHairline, type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: sorted.map((r) => r.region_key),
        axisLabel: { color: chartPalette.inkPrimary, fontSize: 11, fontWeight: 500 },
        axisLine: { lineStyle: { color: chartPalette.borderHairline } },
      },
      series: [
        {
          name: meta.label,
          type: 'bar',
          barMaxWidth: 16,
          data: sorted.map((r) => ({
            value: meta.extract(r),
            itemStyle: {
              color:
                r.region_key === selectedRegion
                  ? chartPalette.signalDangerInk
                  : chartPalette.signalSpend,
              borderRadius: [0, 3, 3, 0],
            },
          })),
          label: {
            show: true,
            position: 'right',
            color: chartPalette.inkSecondary,
            fontFamily: 'JetBrains Mono, monospace',
            fontSize: 10,
          },
        },
      ],
    };
  }, [regionalSummary, meta, selectedRegion, chartPalette]);

  const activeRow = selectedRegion ? byRegion.get(selectedRegion) : undefined;

  return (
    <article className="ledger-card p-5 space-y-4" aria-labelledby="ph-map-heading">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1 max-w-2xl">
          <h2 id="ph-map-heading" className="text-sm font-semibold text-ink-primary">
            Regional intensity, normalized so large regions do not dominate the map
          </h2>
          <p className="text-xs text-ink-secondary">
            Every map metric is normalized (per-project average, national share, or anomaly rate)
            and paired with a sorted horizontal bar chart to neutralize map area bias.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="map-metric-select" className="sr-only">
            Map normalized metric
          </label>
          <select
            id="map-metric-select"
            value={metric}
            onChange={(e) => setMetric(e.target.value as MapMetricKey)}
            className="min-h-[44px] px-3 rounded border border-hairline bg-canvas text-xs font-medium text-ink-primary"
          >
            <option value="avg_cost_m">Avg spend per project (PHP M)</option>
            <option value="spend_share_pct">National spend share (%)</option>
            <option value="psgc_mismatch_pct">PSGC mismatch rate (%)</option>
          </select>

          <div role="group" aria-label="Choropleth interval classification" className="inline-flex rounded border border-hairline overflow-hidden">
            <button
              type="button"
              aria-pressed={classification === 'quantile'}
              onClick={() => setClassification('quantile')}
              className={`min-h-[44px] px-3 text-xs font-medium cursor-pointer ${
                classification === 'quantile'
                  ? 'bg-active text-on-active'
                  : 'bg-card text-ink-secondary hover:bg-subtle'
              }`}
            >
              Quantiles
            </button>
            <button
              type="button"
              aria-pressed={classification === 'equal_interval'}
              onClick={() => setClassification('equal_interval')}
              className={`min-h-[44px] px-3 text-xs font-medium cursor-pointer border-l border-hairline ${
                classification === 'equal_interval'
                  ? 'bg-active text-on-active'
                  : 'bg-card text-ink-secondary hover:bg-subtle'
              }`}
            >
              Equal interval
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
        <div className="space-y-2">
          <div
            ref={mapContainerRef}
            role="region"
            aria-label="Interactive Leaflet choropleth map of Philippine administrative regions"
            className="w-full h-[460px] rounded border border-hairline z-0"
            style={{ backgroundColor: chartPalette.surfaceSubtle }}
          />
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-ink-muted">
            <div className="flex items-center gap-1.5">
              <span>Low</span>
              {CHOROPLETH_RAMP.map((hex) => (
                <span
                  key={hex}
                  className="inline-block w-4 h-3 rounded-xs border border-hairline"
                  style={{ backgroundColor: hex }}
                  aria-hidden="true"
                />
              ))}
              <span>High ({classification === 'quantile' ? '5 quantiles' : '5 equal intervals'})</span>
            </div>
            {activeRow && (
              <span className="font-mono-tabular text-ink-primary font-medium">
                Selected: {activeRow.region_key} ({meta.format(meta.extract(activeRow))})
              </span>
            )}
          </div>
          <p className="text-[11px] text-ink-muted">
            Gray: the source files no projects under BARMM. Boundaries: NAMRIA, PSA, and OCHA (2020)
            via{' '}
            <a
              href="https://www.geoboundaries.org/"
              target="_blank"
              rel="noopener noreferrer"
              className="underline underline-offset-2"
            >
              geoBoundaries
            </a>
            , CC BY 3.0 IGO, simplified.
          </p>
        </div>

        <div>
          <EChartBox
            option={pairedBarOption}
            height={460}
            ariaLabel={`Sorted horizontal bar chart of ${meta.label} across the 16 regions in the ledger`}
          />
        </div>
      </div>
    </article>
  );
}
