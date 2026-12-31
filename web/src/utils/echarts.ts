import { BarChart, HeatmapChart, ScatterChart } from 'echarts/charts';
import {
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  VisualMapComponent,
} from 'echarts/components';
import { init, use } from 'echarts/core';
import { LegacyGridContainLabel } from 'echarts/features';
import { CanvasRenderer } from 'echarts/renderers';

// Register only what the app draws. A new chart type or component must be added here.
use([
  BarChart,
  CanvasRenderer,
  GridComponent,
  HeatmapChart,
  LegacyGridContainLabel,
  LegendComponent,
  MarkLineComponent,
  ScatterChart,
  TooltipComponent,
  VisualMapComponent,
]);

export { init };
