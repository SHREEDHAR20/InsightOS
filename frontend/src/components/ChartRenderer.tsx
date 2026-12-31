import type { Point } from "./charts";
import {
  AreaChartView,
  BarChartView,
  DonutChartView,
  LineChartView,
  PALETTE,
  PieChartView,
} from "./charts";

export interface ChartSpec {
  chart_type: string;
  title?: string;
  x_label?: string;
  y_label?: string;
  data: Point[];
  series?: Point[];
}

export function ChartRenderer({ spec }: { spec: ChartSpec | null | undefined }) {
  if (!spec || !spec.data || spec.data.length === 0) return null;
  const { chart_type, data } = spec;
  switch (chart_type) {
    case "line":
      return <LineChartView data={data} />;
    case "area":
      return <AreaChartView data={data} />;
    case "pie":
      return <PieChartView data={data} />;
    case "donut":
      return <DonutChartView data={data} />;
    case "hbar":
      return <BarChartView data={data} color={PALETTE[1]} horizontal />;
    case "bar":
    default:
      return <BarChartView data={data} />;
  }
}
