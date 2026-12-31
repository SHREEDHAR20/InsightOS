import { useEffect, useState } from "react";
import { api, extractError } from "@/lib/api";
import type { Dataset, PreviewResponse } from "@/lib/types";
import { Card, ErrorBanner, Spinner } from "@/components/ui";
import { DataTable } from "@/components/DataTable";
import { formatDate, formatNumber } from "@/lib/format";

export default function OverviewTab({ dataset }: { dataset: Dataset }) {
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const { data } = await api.get<PreviewResponse>(`/datasets/${dataset.id}/preview`, {
          params: { page, page_size: 50 },
        });
        setPreview(data);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, [dataset.id, page]);

  return (
    <div className="space-y-6">
      <Card title="Dataset details">
        <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
          <div>
            <dt className="text-slate-400">Status</dt>
            <dd className="font-medium capitalize text-slate-800">{dataset.status}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Rows</dt>
            <dd className="font-medium text-slate-800">{formatNumber(dataset.row_count)}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Columns</dt>
            <dd className="font-medium text-slate-800">{dataset.column_count}</dd>
          </div>
          <div>
            <dt className="text-slate-400">Type</dt>
            <dd className="font-medium uppercase text-slate-800">{dataset.file_type}</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-slate-400">Original file</dt>
            <dd className="font-medium text-slate-800">{dataset.original_filename}</dd>
          </div>
          <div className="col-span-2">
            <dt className="text-slate-400">Created</dt>
            <dd className="font-medium text-slate-800">{formatDate(dataset.created_at)}</dd>
          </div>
        </dl>
      </Card>

      <Card title="Data preview" subtitle="First rows of the current (cleaned) version.">
        <ErrorBanner message={error} />
        {loading ? (
          <Spinner />
        ) : preview ? (
          <DataTable
            columns={preview.columns}
            rows={preview.rows}
            page={preview.page}
            totalPages={preview.total_pages}
            onPage={setPage}
          />
        ) : null}
      </Card>
    </div>
  );
}
