import { useEffect, useRef } from 'react';
import type * as echarts from 'echarts';
import { init } from '../utils/echarts';

interface EChartBoxProps {
  option: echarts.EChartsOption;
  height?: number;
  ariaLabel: string;
}

export function EChartBox({ option, height = 320, ariaLabel }: EChartBoxProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const instance = init(el);
    chartRef.current = instance;
    instance.setOption({ animation: !prefersReduced, ...option });

    const observer = new ResizeObserver(() => {
      instance.resize();
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
      instance.dispose();
      chartRef.current = null;
    };
  }, [option]);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label={ariaLabel}
      style={{ width: '100%', height: `${height}px` }}
    />
  );
}
