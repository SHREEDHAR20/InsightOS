import { useEffect, useState } from "react";
import { BarChart3, Sparkles, Wand2 } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { ChartSpec, Dataset, PreviewResponse } from "@/lib/types";
import { Card, EmptyState, ErrorBanner, Spinner } from "@/components/ui";
import {
  AreaChartView,
  BarChartView,
  DonutChartView,
  LineChartView,
  PieChartView,
  ScatterChartView,
} from "@/components/charts";
import { formatNumber } from "@/lib/format";

interface Suggestion {
  chart_type: string;
  x: string | null;
  y: string | null;
  aggregation: string | null;
  title: string;
  reason: string;
}

const CHART_TYPES = ["bar", "hbar", "line", "area", "pie", "donut", "histogram", "scatter", "box", "heatmap"];
const AGGS = ["count", "sum", "mean", "median", "min", "max", "nunique"];

export default function ChartsTab({ dataset }: { dataset: Dataset }) {
  const [columns, setColumns] = useState<string[]>([]);
  const [numericCols, setNumericCols] = useState<string[]>([]);
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [chart, setChart] = useState<ChartSpec | null>(null);
  const [loading, setLoading] = useState(true);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({ chart_type: "bar", x: "", y: "", aggregation: "sum", title: "" });

  useEffect(() => {
    (async () => {
      try {
        const [prev, sugg, prof] = await Promise.all([
          api.get<PreviewResponse>(`/datasets/${dataset.id}/preview`, { params: { page: 1, page_size: 1 } }),
          api.get<{ suggestions: Suggestion[] }>(`/datasets/${dataset.id}/charts/suggest`),
          api.get<{ numeric_columns: string[] }>(`/datasets/${dataset.id}/profile`),
        ]);
        setColumns(prev.data.columns);
        setSuggestions(sugg.data.suggestions);
        setNumericCols(prof.data.numeric_columns);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, [dataset.id]);

  async function build(spec: Partial<typeof form>) {
    const payload = { ...form, ...spec };
    setBuilding(true);
    setError(null);
    try {
      const { data } = await api.post<ChartSpec>(`/datasets/${dataset.id}/charts/build`, {
        chart_type: payload.chart_type,
        x: payload.x || null,
        y: payload.y || null,
        aggregation: payload.aggregation || "count",
        title: payload.title || null,
        top_n: 25,
      });
      setChart(data);
      setForm(payload);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBuilding(false);
    }
  }

  if (loading) return <Spinner label="Preparing charts…" />;

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} />

      <Card title="Chart builder">
        <div className="grid gap-3 sm:grid-cols-5">
          <div>
            <label className="label">Chart type</label>
            <select className="input" value={form.chart_type} onChange={(e) => setForm({ ...form, chart_type: e.target.value })}>
              {CHART_TYPES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label">X column</label>
            <select className="input" value={form.x} onChange={(e) => setForm({ ...form, x: e.target.value })}>
              <option value="">—</option>
              {columns.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Y column (metric)</label>
            <select className="input" value={form.y} onChange={(e) => setForm({ ...form, y: e.target.value })}>
              <option value="">—</option>
              {columns.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Aggregation</label>
            <select className="input" value={form.aggregation} onChange={(e) => setForm({ ...form, aggregation: e.target.value })}>
              {AGGS.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          </div>
          <div className="flex items-end">
            <button className="btn-primary w-full" onClick={() => build({})} disabled={building}>
              <Wand2 className="h-4 w-4" /> Build
            </button>
          </div>
        </div>
      </Card>

      {chart && (
        <Card title={chart.title || "Chart"}>
          <ChartView spec={chart} numericCols={numericCols} />
        </Card>
      )}

      <Card title="Suggested charts" subtitle="Recommended from the inferred schema">
        {suggestions.length === 0 ? (
          <EmptyState title="No suggestions" icon={<BarChart3 className="h-9 w-9" />} />
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {suggestions.map((s, i) => (
              <button
                key={i}
                className="rounded-lg border border-slate-200 p-4 text-left transition-colors hover:border-brand-400 hover:bg-brand-50/40"
                onClick={() =>
                  build({
                    chart_type: s.chart_type,
                    x: s.x || "",
                    y: s.y || "",
                    aggregation: s.aggregation || "count",
                    title: s.title,
                  })
                }
              >
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-brand-500" />
                  <span className="font-medium text-slate-800">{s.title}</span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{s.reason}</p>
                <span className="mt-2 inline-block badge bg-brand-50 text-brand-700">{s.chart_type}</span>
              </button>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

function ChartView({ spec, numericCols }: { spec: ChartSpec; numericCols: string[] }) {
  const type = spec.chart_type;
  if (type === "heatmap") {
    const cols = (spec.columns as string[]) || [];
    const matrix = spec.data as unknown as number[][];
    if (!cols.length) return null;
    return (
      <div className="overflow-auto">
        <table className="text-xs">
          <thead>
            <tr>
              <th className="p-1"></th>
              {cols.map((c) => <th key={c} className="max-w-[80px] truncate p-1 text-slate-500" title={c}>{c}</th>)}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={i}>
                <td className="max-w-[120px] truncate p-1 pr-2 text-right font-medium text-slate-600">{cols[i]}</td>
                {row.map((v, j) => (
                  <td key={j} className="p-1 text-center" style={{ backgroundColor: `rgba(53,96,240,${Math.abs(v) * 0.85})`, color: Math.abs(v) > 0.5 ? "white" : "#334155" }}>
                    {Number(v).toFixed(2)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  if (type === "scatter") {
    const data = spec.data as unknown as { x: number; y: number }[];
    return <ScatterChartView data={data} />;
  }
  if (type === "box") {
    const data = spec.data as unknown as { name: string; min: number; q1: number; median: number; q3: number; max: number }[];
    return (
      <div className="overflow-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            <tr><th className="px-3 py-2">Group</th><th className="px-3 py-2">Min</th><th className="px-3 py-2">Q1</th><th className="px-3 py-2">Median</th><th className="px-3 py-2">Q3</th><th className="px-3 py-2">Max</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.map((d) => (
              <tr key={d.name}>
                <td className="px-3 py-2 font-medium text-slate-700">{d.name}</td>
                <td className="px-3 py-2">{formatNumber(d.min, 2)}</td>
                <td className="px-3 py-2">{formatNumber(d.q1, 2)}</td>
                <td className="px-3 py-2">{formatNumber(d.median, 2)}</td>
                <td className="px-3 py-2">{formatNumber(d.q3, 2)}</td>
                <td className="px-3 py-2">{formatNumber(d.max, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  const data = (spec.data as { name: string; value: number }[]) || [];
  switch (type) {
    case "line":
      return <LineChartView data={data} />;
    case "area":
      return <AreaChartView data={data} />;
    case "pie":
      return <PieChartView data={data} />;
    case "donut":
      return <DonutChartView data={data} />;
    case "hbar":
      return <BarChartView data={data} horizontal color="#16a34a" />;
    default:
      return <BarChartView data={data} />;
  }
}
