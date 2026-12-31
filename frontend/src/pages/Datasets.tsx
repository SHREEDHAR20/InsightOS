import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Database, Download, Trash2, Upload } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { Card, EmptyState, ErrorBanner, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { formatBytes, formatDate, formatNumber } from "@/lib/format";

export default function Datasets() {
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const { data } = await api.get<Dataset[]>("/datasets");
      setDatasets(data);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function onUpload(file: File) {
    setError(null);
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("name", file.name.replace(/\.[^.]+$/, ""));
      const { data } = await api.post<Dataset>("/datasets/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      navigate(`/app/datasets/${data.id}`);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function remove(d: Dataset) {
    if (!confirm(`Delete dataset "${d.name}"? This cannot be undone.`)) return;
    try {
      await api.delete(`/datasets/${d.id}`);
      setDatasets((prev) => prev.filter((x) => x.id !== d.id));
    } catch (err) {
      setError(extractError(err));
    }
  }

  return (
    <div>
      <PageHeader
        title="Datasets"
        subtitle="Upload, manage and analyze your data."
        actions={
          <>
            <button className="btn-primary" onClick={() => fileRef.current?.click()} disabled={busy}>
              <Upload className="h-4 w-4" /> Upload
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".csv,.xlsx,.xls"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
            />
          </>
        }
      />
      <ErrorBanner message={error} />

      {loading ? (
        <Spinner />
      ) : datasets.length === 0 ? (
        <Card>
          <EmptyState
            title="No datasets yet"
            description="Upload a CSV or Excel file to get started."
            icon={<Database className="h-10 w-10" />}
            action={
              <button className="btn-primary mt-2" onClick={() => fileRef.current?.click()}>
                <Upload className="h-4 w-4" /> Upload file
              </button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {datasets.map((d) => (
            <div key={d.id} className="card flex flex-col p-5">
              <div className="flex items-start justify-between">
                <Link to={`/app/datasets/${d.id}`} className="min-w-0">
                  <h3 className="truncate font-semibold text-slate-800 hover:text-brand-600">{d.name}</h3>
                  <p className="truncate text-xs text-slate-400">{d.original_filename}</p>
                </Link>
                <StatusBadge status={d.status} />
              </div>
              <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-slate-50 py-2">
                  <p className="text-sm font-semibold text-slate-800">{formatNumber(d.row_count)}</p>
                  <p className="text-[11px] text-slate-400">rows</p>
                </div>
                <div className="rounded-lg bg-slate-50 py-2">
                  <p className="text-sm font-semibold text-slate-800">{d.column_count}</p>
                  <p className="text-[11px] text-slate-400">cols</p>
                </div>
                <div className="rounded-lg bg-slate-50 py-2">
                  <p className="text-sm font-semibold text-slate-800">{formatBytes(d.size_bytes)}</p>
                  <p className="text-[11px] text-slate-400">size</p>
                </div>
              </div>
              <p className="mt-3 text-[11px] text-slate-400">
                {d.is_demo ? "Demo dataset · " : ""}created {formatDate(d.created_at)}
              </p>
              <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                <Link to={`/app/datasets/${d.id}`} className="btn-secondary flex-1 text-sm">
                  Open <Download className="h-3.5 w-3.5 rotate-90" />
                </Link>
                <button className="btn-ghost p-2 text-rose-500 hover:bg-rose-50" onClick={() => remove(d)} title="Delete">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
