import { useEffect, useMemo, useState } from "react";
import { Eraser, Eye, Play, Plus, RotateCcw, Trash2 } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type {
  CleaningHistoryEntry,
  CleaningOperationSpec,
  CleaningResult,
  Dataset,
  PreviewResponse,
} from "@/lib/types";
import { Card, EmptyState, ErrorBanner, Spinner } from "@/components/ui";
import { formatDate, formatNumber } from "@/lib/format";

const OP_LABELS: Record<string, string> = {
  drop_duplicates: "Drop duplicate rows",
  drop_missing_rows: "Drop rows with missing values",
  fill_missing: "Fill missing values",
  drop_columns: "Drop columns",
  rename_columns: "Rename columns",
  standardize_columns: "Standardize column names (snake_case)",
  convert_type: "Convert column type",
  trim_whitespace: "Trim whitespace",
  clip_outliers: "Clip outliers (IQR)",
};

const OPS_REQUIRING_COLUMNS = ["drop_duplicates", "drop_missing_rows", "drop_columns", "trim_whitespace"];
const OPS_REQUIRING_SINGLE = ["fill_missing", "convert_type", "clip_outliers"];

const TYPE_TARGETS = ["numeric", "integer", "string", "datetime", "boolean", "category"];
const FILL_STRATEGIES = ["mean", "median", "mode", "constant", "drop"];

export default function CleaningTab({
  dataset,
  onChanged,
}: {
  dataset: Dataset;
  onChanged: () => void;
}) {
  const [columns, setColumns] = useState<string[]>([]);
  const [queue, setQueue] = useState<CleaningOperationSpec[]>([]);
  const [opType, setOpType] = useState("drop_duplicates");
  const [selectedCols, setSelectedCols] = useState<string[]>([]);
  const [singleCol, setSingleCol] = useState("");
  const [strategy, setStrategy] = useState("mean");
  const [constValue, setConstValue] = useState("");
  const [target, setTarget] = useState("numeric");
  const [renameMap, setRenameMap] = useState<{ from: string; to: string }[]>([{ from: "", to: "" }]);
  const [previewResult, setPreviewResult] = useState<CleaningResult | null>(null);
  const [applyResult, setApplyResult] = useState<CleaningResult | null>(null);
  const [history, setHistory] = useState<CleaningHistoryEntry[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [prev, hist] = await Promise.all([
          api.get<PreviewResponse>(`/datasets/${dataset.id}/preview`, { params: { page: 1, page_size: 1 } }),
          api.get<CleaningHistoryEntry[]>(`/datasets/${dataset.id}/cleaning-history`),
        ]);
        setColumns(prev.data.columns);
        setHistory(hist.data);
      } catch (err) {
        setError(extractError(err));
      }
    })();
  }, [dataset.id]);

  const needsColumns = OPS_REQUIRING_COLUMNS.includes(opType);
  const needsSingle = OPS_REQUIRING_SINGLE.includes(opType);

  function buildSpec(): CleaningOperationSpec | null {
    const params: Record<string, unknown> = {};
    if (needsColumns && selectedCols.length) params.columns = selectedCols;
    if (opType === "drop_duplicates" && selectedCols.length) params.subset = selectedCols;
    if (needsSingle) {
      if (!singleCol) return null;
      params.column = singleCol;
    }
    if (opType === "fill_missing") {
      params.strategy = strategy;
      if (strategy === "constant") params.value = constValue;
    }
    if (opType === "convert_type") params.target = target;
    if (opType === "rename_columns") {
      const mapping: Record<string, string> = {};
      renameMap.forEach(({ from, to }) => {
        if (from && to) mapping[from] = to;
      });
      if (!Object.keys(mapping).length) return null;
      params.mapping = mapping;
      return { type: opType, params };
    }
    return { type: opType, params };
  }

  function addToQueue() {
    const spec = buildSpec();
    if (!spec) {
      setError("Please configure the operation parameters.");
      return;
    }
    setError(null);
    setQueue((q) => [...q, spec]);
    setSelectedCols([]);
    setSingleCol("");
    setRenameMap([{ from: "", to: "" }]);
    setPreviewResult(null);
    setApplyResult(null);
  }

  function specLabel(s: CleaningOperationSpec): string {
    const parts = Object.entries(s.params)
      .map(([k, v]) => `${k}=${Array.isArray(v) ? v.join(", ") : JSON.stringify(v)}`)
      .join(", ");
    return `${OP_LABELS[s.type] ?? s.type}${parts ? ` (${parts})` : ""}`;
  }

  async function run(apply: boolean) {
    if (!queue.length) {
      setError("Add at least one operation.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const { data } = await api.post<CleaningResult>(`/datasets/${dataset.id}/clean`, {
        operations: queue,
        apply,
      });
      if (apply) {
        setApplyResult(data);
        setPreviewResult(null);
        setQueue([]);
        const hist = await api.get<CleaningHistoryEntry[]>(`/datasets/${dataset.id}/cleaning-history`);
        setHistory(hist.data);
        onChanged();
      } else {
        setPreviewResult(data);
      }
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBusy(false);
    }
  }

  const result = applyResult ?? previewResult;

  return (
    <div className="space-y-6">
      <ErrorBanner message={error} />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Build cleaning pipeline" subtitle="Operations run in order. Original data is never overwritten.">
          <div className="space-y-4">
            <div>
              <label className="label">Operation</label>
              <select className="input" value={opType} onChange={(e) => { setOpType(e.target.value); setSelectedCols([]); setSingleCol(""); }}>
                {Object.entries(OP_LABELS).map(([v, l]) => (
                  <option key={v} value={v}>{l}</option>
                ))}
              </select>
            </div>

            {needsColumns && (
              <div>
                <label className="label">
                  Columns {opType === "drop_duplicates" ? "(optional subset)" : ""}
                </label>
                <div className="max-h-40 overflow-auto rounded-lg border border-slate-200 p-2">
                  {columns.map((c) => (
                    <label key={c} className="flex items-center gap-2 px-1 py-1 text-sm">
                      <input
                        type="checkbox"
                        checked={selectedCols.includes(c)}
                        onChange={(e) =>
                          setSelectedCols((prev) =>
                            e.target.checked ? [...prev, c] : prev.filter((x) => x !== c)
                          )
                        }
                      />
                      {c}
                    </label>
                  ))}
                </div>
              </div>
            )}

            {needsSingle && (
              <div>
                <label className="label">Column</label>
                <select className="input" value={singleCol} onChange={(e) => setSingleCol(e.target.value)}>
                  <option value="">Select a column…</option>
                  {columns.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
            )}

            {opType === "fill_missing" && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label">Strategy</label>
                  <select className="input" value={strategy} onChange={(e) => setStrategy(e.target.value)}>
                    {FILL_STRATEGIES.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                {strategy === "constant" && (
                  <div>
                    <label className="label">Value</label>
                    <input className="input" value={constValue} onChange={(e) => setConstValue(e.target.value)} />
                  </div>
                )}
              </div>
            )}

            {opType === "convert_type" && (
              <div>
                <label className="label">Target type</label>
                <select className="input" value={target} onChange={(e) => setTarget(e.target.value)}>
                  {TYPE_TARGETS.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </div>
            )}

            {opType === "rename_columns" && (
              <div className="space-y-2">
                <label className="label">Renames</label>
                {renameMap.map((r, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <select
                      className="input"
                      value={r.from}
                      onChange={(e) =>
                        setRenameMap((m) => m.map((x, j) => (j === i ? { ...x, from: e.target.value } : x)))
                      }
                    >
                      <option value="">from…</option>
                      {columns.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                    <input
                      className="input"
                      placeholder="to…"
                      value={r.to}
                      onChange={(e) =>
                        setRenameMap((m) => m.map((x, j) => (j === i ? { ...x, to: e.target.value } : x)))
                      }
                    />
                    <button className="btn-ghost p-2" onClick={() => setRenameMap((m) => m.filter((_, j) => j !== i))}>
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
                <button className="btn-secondary text-sm" onClick={() => setRenameMap((m) => [...m, { from: "", to: "" }])}>
                  <Plus className="h-4 w-4" /> Add rename
                </button>
              </div>
            )}

            <button className="btn-secondary w-full" onClick={addToQueue}>
              <Plus className="h-4 w-4" /> Add to pipeline
            </button>
          </div>
        </Card>

        <Card
          title="Pipeline"
          subtitle={`${queue.length} operation(s) queued`}
          actions={
            queue.length > 0 && (
              <button className="btn-ghost text-sm" onClick={() => { setQueue([]); setPreviewResult(null); setApplyResult(null); }}>
                <RotateCcw className="h-3.5 w-3.5" /> Clear
              </button>
            )
          }
        >
          {queue.length === 0 ? (
            <EmptyState title="Pipeline is empty" description="Add operations from the builder to preview and apply them." icon={<Eraser className="h-9 w-9" />} />
          ) : (
            <ol className="space-y-2">
              {queue.map((s, i) => (
                <li key={i} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-sm">
                  <span className="text-slate-700">
                    <span className="mr-2 font-mono text-xs text-slate-400">{i + 1}.</span>
                    {specLabel(s)}
                  </span>
                  <button
                    className="btn-ghost p-1.5 text-rose-500 hover:bg-rose-50"
                    onClick={() => setQueue((q) => q.filter((_, j) => j !== i))}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ol>
          )}
          {queue.length > 0 && (
            <div className="mt-4 flex gap-2">
              <button className="btn-secondary flex-1" onClick={() => run(false)} disabled={busy}>
                <Eye className="h-4 w-4" /> Preview
              </button>
              <button className="btn-primary flex-1" onClick={() => run(true)} disabled={busy}>
                <Play className="h-4 w-4" /> Apply
              </button>
            </div>
          )}
        </Card>
      </div>

      {busy && <Spinner label="Running pipeline…" />}

      {result && (
        <Card title={applyResult ? "Applied result" : "Preview (dry run)"}>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <Diff label="Rows" before={result.before.row_count} after={result.after.row_count} />
            <Diff label="Columns" before={result.before.column_count} after={result.after.column_count} />
            <Diff label="Missing values" before={result.before.missing_values} after={result.after.missing_values} />
            <Diff label="Duplicate rows" before={result.before.duplicate_rows} after={result.after.duplicate_rows} />
          </div>
          <div className="mt-4 space-y-1 text-sm">
            {result.operations.map((o, i) => (
              <div key={i} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <span className="text-slate-700">{o.description}</span>
                <span className="text-xs text-slate-400">
                  {o.rows_before}→{o.rows_after} rows · {o.cols_before}→{o.cols_after} cols
                </span>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card title="Cleaning history">
        {history.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-400">No cleaning operations applied yet.</p>
        ) : (
          <div className="overflow-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Operation</th>
                  <th className="px-3 py-2">Description</th>
                  <th className="px-3 py-2">Rows</th>
                  <th className="px-3 py-2">When</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="px-3 py-2 font-medium text-slate-700">{h.operation_type}</td>
                    <td className="px-3 py-2 text-slate-600">{h.description}</td>
                    <td className="px-3 py-2 text-slate-500">{h.rows_before}→{h.rows_after}</td>
                    <td className="px-3 py-2 text-xs text-slate-400">{formatDate(h.created_at)}</td>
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

function Diff({ label, before, after }: { label: string; before: number; after: number }) {
  const delta = after - before;
  return (
    <div className="rounded-lg bg-slate-50 p-3">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="mt-0.5 font-semibold text-slate-800">
        {formatNumber(before)} → {formatNumber(after)}
      </p>
      {delta !== 0 && (
        <p className={`text-xs ${delta < 0 ? "text-emerald-600" : "text-amber-600"}`}>
          {delta > 0 ? "+" : ""}
          {formatNumber(delta)}
        </p>
      )}
    </div>
  );
}
