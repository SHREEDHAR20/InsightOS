import { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { api, extractError, getToken } from "@/lib/api";
import type { Dataset, Report } from "@/lib/types";
import { Card, EmptyState, ErrorBanner, PageHeader, Spinner } from "@/components/ui";
import { formatBytes, formatDate } from "@/lib/format";

export default function Reports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [datasets, setDatasets] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [r, d] = await Promise.all([
          api.get<Report[]>("/reports"),
          api.get<Dataset[]>("/datasets"),
        ]);
        setReports(r.data);
        setDatasets(Object.fromEntries(d.data.map((x) => [x.id, x.name])));
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  async function download(report: Report) {
    try {
      const token = getToken();
      const res = await fetch(`${api.defaults.baseURL}/reports/${report.id}/download`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error("Download failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `insightos_report.${report.report_type === "excel" ? "xlsx" : report.report_type}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractError(err));
    }
  }

  if (loading) return <Spinner />;

  return (
    <div>
      <PageHeader title="Reports" subtitle="Every report you have generated, across all datasets." />
      <ErrorBanner message={error} />

      <Card>
        {reports.length === 0 ? (
          <EmptyState
            title="No reports yet"
            description="Open a dataset and use the Reports tab to generate PDF, Excel or CSV outputs."
            icon={<FileText className="h-10 w-10" />}
          />
        ) : (
          <div className="overflow-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Title</th>
                  <th className="px-3 py-2">Dataset</th>
                  <th className="px-3 py-2">Type</th>
                  <th className="px-3 py-2">Size</th>
                  <th className="px-3 py-2">Created</th>
                  <th className="px-3 py-2"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-3 py-2 font-medium text-slate-700">{r.title}</td>
                    <td className="px-3 py-2 text-slate-500">{datasets[r.dataset_id] ?? r.dataset_id.slice(0, 8)}</td>
                    <td className="px-3 py-2"><span className="badge bg-slate-100 text-slate-600">{r.report_type.toUpperCase()}</span></td>
                    <td className="px-3 py-2 text-slate-500">{formatBytes(r.size_bytes)}</td>
                    <td className="px-3 py-2 text-xs text-slate-400">{formatDate(r.created_at)}</td>
                    <td className="px-3 py-2 text-right">
                      <button className="btn-secondary text-sm" onClick={() => download(r)}>
                        <Download className="h-4 w-4" /> Download
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
