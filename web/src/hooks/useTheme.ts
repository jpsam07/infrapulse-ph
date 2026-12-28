import { useCallback, useEffect, useMemo, useState } from 'react';

export type ThemeMode = 'light' | 'dark';

export interface ChartPalette {
  surfaceCard: string;
  surfaceSubtle: string;
  borderHairline: string;
  inkPrimary: string;
  inkSecondary: string;
  inkMuted: string;
  signalSpend: string;
  signalRain: string;
  signalWarnInk: string;
  signalDangerInk: string;
  signalOkInk: string;
  heatmapLow: string;
  heatmapMid: string;
  heatmapHigh: string;
  heatmapLabel: string;
}

const LIGHT_PALETTE: ChartPalette = {
  surfaceCard: '#FFFFFF',
  surfaceSubtle: '#F2F0EC',
  borderHairline: '#E4E2DC',
  inkPrimary: '#14171A',
  inkSecondary: '#4F565E',
  inkMuted: '#697077',
  signalSpend: '#1B5E9E',
  signalRain: '#0F766E',
  signalWarnInk: '#92400E',
  signalDangerInk: '#991B1B',
  signalOkInk: '#1E603A',
  heatmapLow: '#F8F7F4',
  heatmapMid: '#DCEAF7',
  heatmapHigh: '#7EB2E6',
  heatmapLabel: '#14171A',
};

const DARK_PALETTE: ChartPalette = {
  surfaceCard: '#191C20',
  surfaceSubtle: '#22262B',
  borderHairline: '#2E343B',
  inkPrimary: '#F2F0EC',
  inkSecondary: '#B3B9C1',
  inkMuted: '#8E96A0',
  signalSpend: '#60A5FA',
  signalRain: '#2DD4BF',
  signalWarnInk: '#FCD34D',
  signalDangerInk: '#FCA5A5',
  signalOkInk: '#86EFAC',
  heatmapLow: '#191C20',
  heatmapMid: '#1E3A5F',
  heatmapHigh: '#2563EB',
  heatmapLabel: '#F2F0EC',
};

function readInitialTheme(): ThemeMode {
  if (typeof document !== 'undefined') {
    const attr = document.documentElement.getAttribute('data-theme');
    if (attr === 'dark' || attr === 'light') return attr;
  }
  if (typeof window !== 'undefined') {
    try {
      const saved = window.localStorage.getItem('infrapulse-theme');
      if (saved === 'dark' || saved === 'light') return saved;
    } catch {
      // Ignore storage access errors in restricted browsers.
    }
    if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return 'dark';
    }
  }
  return 'light';
}

export function useTheme() {
  const [theme, setTheme] = useState<ThemeMode>(readInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      window.localStorage.setItem('infrapulse-theme', theme);
    } catch {
      // Ignore storage errors.
    }
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  }, []);

  const chartPalette = useMemo<ChartPalette>(
    () => (theme === 'dark' ? DARK_PALETTE : LIGHT_PALETTE),
    [theme]
  );

  return { theme, toggleTheme, chartPalette };
}
