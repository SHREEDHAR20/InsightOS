import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, Loader2 } from "lucide-react";
import { api, extractError, getToken } from "@/lib/api";
import type { Dataset, Report } from "@/lib/types";
import { Card, ErrorBanner } from "@/components/ui";
import { formatBytes, formatDate } from "@/lib/format";

const TYPES = [
  { id: "pdf", label: "PDF report", icon: FileText, desc: "KPIs, insights and tables (ReportLab)" },
  { id: "excel", label: "Excel workbook", icon: FileSpreadsheet, desc: "Summary sheet + full data (OpenPyXL)" },
  { id: "csv", label: "CSV export", icon: FileText, desc: "Current cleaned dataset as CSV" },
];

export function ReportsPanel({ datasetId }: { datasetId: string }) {
  const [reports, setReports] = useState<Report[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const { data } = await api.get<Report[]>("/reports");
      setReports(data.filter((r) => r.dataset_id === datasetId));
    } catch (err) {
      setError(extractError(err));
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasetId]);

  async function generate(type: string) {
    setBusy(type);
    setError(null);
    try {
      await api.post<Report>("/reports/generate", { dataset_id: datasetId, report_type: type });
      await load();
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBusy(null);
    }
  }

  async function download(id: number, type: string) {
    try {
      const token = getToken();
      const res = await fetch(`${api.defaults.baseURL}/reports/${id}/download`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error("Download failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `insightos_report.${type === "excel" ? "xlsx" : type}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractError(err));
    }
  }

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} />
      <div className="grid gap-4 sm:grid-cols-3">
        {TYPES.map(({ id, label, icon: Icon, desc }) => (
          <div key={id} className="card flex flex-col p-5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <Icon className="h-5 w-5" />
            </div>
            <h3 className="mt-3 font-semibold text-slate-800">{label}</h3>
            <p className="mt-1 flex-1 text-sm text-slate-500">{desc}</p>
            <button className="btn-primary mt-4" onClick={() => generate(id)} disabled={busy !== null}>
              {busy === id ? <Loader2 className="h-4 w-4 animate-spin" /> : "Generate"}
            </button>
          </div>
        ))}
      </div>

      <Card title="Generated reports">
        {reports.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">No reports generated yet.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {reports.map((r) => (
              <div key={r.id} className="flex items-center justify-between py-3">
                <div>
                  <p className="font-medium text-slate-800">{r.title}</p>
                  <p className="text-xs text-slate-400">
                    {r.report_type.toUpperCase()} · {formatBytes(r.size_bytes)} · {formatDate(r.created_at)}
                  </p>
                </div>
                <button className="btn-secondary text-sm" onClick={() => download(r.id, r.report_type)}>
                  <Download className="h-4 w-4" /> Download
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

export default function ReportsTab({ dataset }: { dataset: Dataset }) {
  return <ReportsPanel datasetId={dataset.id} />;
}
