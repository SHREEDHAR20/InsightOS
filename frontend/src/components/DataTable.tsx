import { ChevronLeft, ChevronRight } from "lucide-react";

export function DataTable({
  columns,
  rows,
  page,
  totalPages,
  onPage,
}: {
  columns: string[];
  rows: Record<string, unknown>[];
  page?: number;
  totalPages?: number;
  onPage?: (p: number) => void;
}) {
  const render = (v: unknown) => {
    if (v === null || v === undefined) return <span className="text-slate-300">—</span>;
    if (typeof v === "number") return Number.isInteger(v) ? v.toLocaleString() : v.toFixed(3);
    if (typeof v === "boolean") return v ? "true" : "false";
    const s = String(v);
    return s.length > 60 ? s.slice(0, 60) + "…" : s;
  };

  return (
    <div>
      <div className="overflow-auto rounded-lg border border-slate-200 max-h-[560px]">
        <table className="min-w-full text-sm">
          <thead className="sticky top-0 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
            <tr>
              {columns.map((c) => (
                <th key={c} className="whitespace-nowrap px-3 py-2 font-medium">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((r, i) => (
              <tr key={i} className="hover:bg-slate-50">
                {columns.map((c) => (
                  <td key={c} className="whitespace-nowrap px-3 py-2 text-slate-700">
                    {render(r[c])}
                  </td>
                ))}
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={columns.length} className="px-3 py-8 text-center text-slate-400">
                  No rows
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {page !== undefined && totalPages !== undefined && (
        <div className="mt-3 flex items-center justify-between text-sm text-slate-500">
          <span>
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              className="btn-secondary"
              disabled={page <= 1}
              onClick={() => onPage?.(page - 1)}
            >
              <ChevronLeft className="h-4 w-4" /> Prev
            </button>
            <button
              className="btn-secondary"
              disabled={page >= totalPages}
              onClick={() => onPage?.(page + 1)}
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
