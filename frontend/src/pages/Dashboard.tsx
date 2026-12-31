import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Database,
  FileText,
  MessageSquare,
  Sparkles,
  TrendingUp,
  Upload,
} from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { KpiCard } from "@/components/KpiCard";
import { Card, EmptyState, ErrorBanner, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { formatNumber } from "@/lib/format";
import { useAuth } from "@/store/auth";

interface HistoryPayload {
  datasets: Dataset[];
  activity: { dataset_id: string; activity_type: string; detail: string; created_at: string }[];
  reports: { id: number; dataset_id: string; title: string; report_type: string; created_at: string }[];
  conversations: { id: number; dataset_id: string; title: string; created_at: string }[];
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState<HistoryPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const h = await api.get<HistoryPayload>("/history");
        setData(h.data);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <Spinner label="Loading dashboard…" />;

  const totalRows = (data?.datasets ?? []).reduce((s, d) => s + d.row_count, 0);

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name?.split(" ")[0] || "analyst"}`}
        subtitle="Your business-intelligence workspace at a glance."
        actions={
          <Link to="/app/datasets" className="btn-primary">
            <Upload className="h-4 w-4" /> Upload dataset
          </Link>
        }
      />
      <ErrorBanner message={error} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Datasets" value={data?.datasets.length ?? 0} icon={<Database className="h-5 w-5" />} />
        <KpiCard label="Rows analyzed" value={totalRows} icon={<TrendingUp className="h-5 w-5" />} tone="emerald" />
        <KpiCard label="Reports" value={data?.reports.length ?? 0} icon={<FileText className="h-5 w-5" />} tone="amber" />
        <KpiCard
          label="Copilot sessions"
          value={data?.conversations.length ?? 0}
          icon={<MessageSquare className="h-5 w-5" />}
          tone="slate"
        />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <Card
            title="Recent datasets"
            actions={
              <Link to="/app/datasets" className="btn-ghost text-sm">
                View all <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            }
          >
            {data && data.datasets.length > 0 ? (
              <div className="divide-y divide-slate-100">
                {data.datasets.slice(0, 5).map((d) => (
                  <Link
                    key={d.id}
                    to={`/app/datasets/${d.id}`}
                    className="flex items-center justify-between py-3 hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-medium text-slate-800">{d.name}</p>
                      <p className="text-xs text-slate-400">
                        {formatNumber(d.row_count)} rows · {d.column_count} cols
                        {d.is_demo && " · demo"}
                      </p>
                    </div>
                    <StatusBadge status={d.status} />
                  </Link>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No datasets yet"
                description="Upload a CSV or Excel file to get started."
                icon={<Database className="h-10 w-10" />}
                action={
                  <Link to="/app/datasets" className="btn-primary mt-2">
                    <Upload className="h-4 w-4" /> Upload dataset
                  </Link>
                }
              />
            )}
          </Card>
        </div>

        <div className="space-y-6">
          <Card title="Quick actions">
            <div className="space-y-2">
              <Link to="/app/datasets" className="flex items-center gap-3 rounded-lg border border-slate-200 p-3 hover:bg-slate-50">
                <Upload className="h-4 w-4 text-brand-600" />
                <span className="text-sm text-slate-700">Upload a dataset</span>
              </Link>
              <Link to="/app/copilot" className="flex items-center gap-3 rounded-lg border border-slate-200 p-3 hover:bg-slate-50">
                <MessageSquare className="h-4 w-4 text-brand-600" />
                <span className="text-sm text-slate-700">Ask the AI Copilot</span>
              </Link>
            </div>
          </Card>

          <Card title="How it works">
            <ol className="space-y-3 text-sm text-slate-600">
              {[
                "Upload CSV or Excel — originals are never overwritten.",
                "Automated profiling scores data quality.",
                "Clean with deterministic, previewable operations.",
                "Explore KPIs, charts and an interactive dashboard.",
                "Ask the Copilot — answers use a controlled query layer.",
              ].map((t, i) => (
                <li key={i} className="flex gap-3">
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">
                    {i + 1}
                  </span>
                  {t}
                </li>
              ))}
            </ol>
            <div className="mt-4 flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
              <Sparkles className="h-4 w-4 text-brand-500" />
              The LLM never receives raw rows and never runs code.
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
