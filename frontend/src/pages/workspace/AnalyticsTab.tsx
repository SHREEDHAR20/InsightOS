import { useEffect, useState } from "react";
import { Lightbulb, TrendingUp } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset, FullAnalytics } from "@/lib/types";
import { KpiCard } from "@/components/KpiCard";
import { Card, ErrorBanner, Spinner } from "@/components/ui";
import { BarChartView, LineChartView } from "@/components/charts";
import { formatCompact, formatNumber } from "@/lib/format";

export default function AnalyticsTab({ dataset }: { dataset: Dataset }) {
  const [analytics, setAnalytics] = useState<FullAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const { data } = await api.get<FullAnalytics>(`/datasets/${dataset.id}/analytics`);
        setAnalytics(data);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, [dataset.id]);

  if (loading) return <Spinner label="Computing analytics…" />;
  if (error) return <ErrorBanner message={error} />;
  if (!analytics) return null;

  const { kpis, insights, numeric, categorical, time_series } = analytics;

  const groupedKpis = kpis.reduce<Record<string, typeof kpis>>((acc, k) => {
    (acc[k.category] = acc[k.category] || []).push(k);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      {kpis.length > 0 && (
        <div className="space-y-5">
          {Object.entries(groupedKpis).map(([cat, items]) => (
            <div key={cat}>
              <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-400">{cat}</h3>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {items.map((k) => (
                  <KpiCard
                    key={k.key}
                    label={k.label}
                    value={k.value}
                    unit={k.unit === "currency" ? "" : k.unit}
                    hint={k.definition}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {insights.length > 0 && (
        <Card title="Automated insights" subtitle="Deterministic findings computed from the data">
          <ul className="space-y-2">
            {insights.map((ins, i) => (
              <li key={i} className="flex items-start gap-3 rounded-lg bg-brand-50/60 px-3 py-2.5 text-sm">
                <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  <span className="font-semibold text-slate-700">{ins.title}.</span>{" "}
                  <span className="text-slate-600">{ins.detail}</span>
                </span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {time_series && time_series.series.length > 1 && (
        <Card
          title={`${time_series.metric ?? "Records"} over time`}
          subtitle={`Monthly · ${time_series.series.length} periods`}
          actions={
            time_series.period_over_period_growth_pct !== null && (
              <span className="badge bg-slate-100 text-slate-600">
                <TrendingUp className="h-3.5 w-3.5" />
                {time_series.period_over_period_growth_pct}% MoM
              </span>
            )
          }
        >
          <LineChartView data={time_series.series.map((s) => ({ name: s.period, value: s.value }))} />
        </Card>
      )}

      {Object.keys(numeric).length > 0 && (
        <div className="grid gap-6 lg:grid-cols-2">
          {Object.values(numeric).map((n) => (
            <Card key={n.column} title={`Distribution · ${n.column}`}>
              <div className="mb-3 grid grid-cols-4 gap-2 text-center text-xs">
                <Stat label="Min" value={n.min} />
                <Stat label="Mean" value={n.mean} />
                <Stat label="Median" value={n.median} />
                <Stat label="Max" value={n.max} />
              </div>
              <BarChartView
                data={n.distribution.map((d) => ({ name: d.bin, value: d.count }))}
                color="#06b6d4"
              />
            </Card>
          ))}
        </div>
      )}

      {Object.keys(categorical).length > 0 && (
        <div className="grid gap-6 lg:grid-cols-2">
          {Object.values(categorical).map((c) => (
            <Card key={c.column} title={`Top values · ${c.column}`} subtitle={`${formatNumber(c.unique_count)} unique`}>
              <BarChartView
                data={c.top_values.map((v) => ({ name: v.value, value: v.count }))}
                horizontal
                color="#16a34a"
              />
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg bg-slate-50 py-2">
      <p className="text-slate-400">{label}</p>
      <p className="font-semibold text-slate-700">{formatCompact(value)}</p>
    </div>
  );
}
