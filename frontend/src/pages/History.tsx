import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, Eraser, FileText, MessageSquare, Database } from "lucide-react";
import { api, extractError } from "@/lib/api";
import { Card, ErrorBanner, PageHeader, Spinner } from "@/components/ui";
import { formatDate, formatNumber } from "@/lib/format";

interface HistoryPayload {
  datasets: { id: string; name: string; status: string; row_count: number; created_at: string }[];
  activity: { dataset_id: string; activity_type: string; detail: string; created_at: string }[];
  cleaning: { dataset_id: string; operation_type: string; description: string; created_at: string }[];
  conversations: { id: number; dataset_id: string; title: string; created_at: string }[];
  reports: { id: number; dataset_id: string; title: string; report_type: string; created_at: string }[];
}

export default function History() {
  const [data, setData] = useState<HistoryPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get<HistoryPayload>("/history", { params: { limit: 50 } });
        setData(data);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <Spinner />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  const datasetName = (id: string) => data.datasets.find((d) => d.id === id)?.name ?? id.slice(0, 8);

  return (
    <div>
      <PageHeader title="Analysis History" subtitle="Datasets, cleaning steps, copilot sessions and reports." />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Datasets" subtitle={`${data.datasets.length} total`}>
          {data.datasets.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">No datasets.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {data.datasets.map((d) => (
                <li key={d.id} className="flex items-center justify-between py-2.5">
                  <Link to={`/app/datasets/${d.id}`} className="flex items-center gap-2 text-sm font-medium text-slate-700 hover:text-brand-600">
                    <Database className="h-4 w-4 text-slate-400" />
                    {d.name}
                  </Link>
                  <span className="text-xs text-slate-400">
                    {formatNumber(d.row_count)} rows · {formatDate(d.created_at)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Activity log" subtitle={`${data.activity.length} events`}>
          {data.activity.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">No activity recorded.</p>
          ) : (
            <ul className="max-h-80 space-y-2 overflow-auto">
              {data.activity.map((a, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <Activity className="mt-0.5 h-4 w-4 shrink-0 text-brand-500" />
                  <div>
                    <p className="text-slate-700">{a.detail}</p>
                    <p className="text-xs text-slate-400">
                      {datasetName(a.dataset_id)} · {a.activity_type} · {formatDate(a.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Cleaning operations" subtitle={`${data.cleaning.length} recorded`}>
          {data.cleaning.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">No cleaning operations.</p>
          ) : (
            <ul className="max-h-80 space-y-2 overflow-auto">
              {data.cleaning.map((c, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <Eraser className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
                  <div>
                    <p className="text-slate-700">{c.description}</p>
                    <p className="text-xs text-slate-400">
                      {datasetName(c.dataset_id)} · {formatDate(c.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Copilot sessions" subtitle={`${data.conversations.length} sessions`}>
          {data.conversations.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">No conversations yet.</p>
          ) : (
            <ul className="max-h-80 space-y-2 overflow-auto">
              {data.conversations.map((c) => (
                <li key={c.id} className="flex items-start gap-2 text-sm">
                  <MessageSquare className="mt-0.5 h-4 w-4 shrink-0 text-brand-500" />
                  <div>
                    <p className="text-slate-700">{c.title}</p>
                    <p className="text-xs text-slate-400">
                      {datasetName(c.dataset_id)} · {formatDate(c.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Reports" subtitle={`${data.reports.length} generated`} className="lg:col-span-2">
          {data.reports.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">No reports generated.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {data.reports.map((r) => (
                <li key={r.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span className="flex items-center gap-2 text-slate-700">
                    <FileText className="h-4 w-4 text-slate-400" />
                    {r.title}
                  </span>
                  <span className="text-xs text-slate-400">
                    {r.report_type.toUpperCase()} · {datasetName(r.dataset_id)} · {formatDate(r.created_at)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
