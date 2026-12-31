import type { ReactNode } from "react";
import { formatCompact } from "@/lib/format";

export function KpiCard({
  label,
  value,
  unit,
  hint,
  icon,
  tone = "brand",
}: {
  label: string;
  value: number | string;
  unit?: string;
  hint?: string;
  icon?: ReactNode;
  tone?: "brand" | "emerald" | "amber" | "rose" | "slate";
}) {
  const tones: Record<string, string> = {
    brand: "bg-brand-50 text-brand-700",
    emerald: "bg-emerald-50 text-emerald-700",
    amber: "bg-amber-50 text-amber-700",
    rose: "bg-rose-50 text-rose-700",
    slate: "bg-slate-100 text-slate-600",
  };
  const display =
    typeof value === "number" ? formatCompact(value) : value;
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between">
        <p className="text-sm text-slate-500">{label}</p>
        {icon && (
          <span className={`rounded-lg p-2 ${tones[tone]}`}>{icon}</span>
        )}
      </div>
      <p className="mt-3 text-2xl font-semibold text-slate-900">
        {display}
        {unit && <span className="ml-1 text-base font-normal text-slate-400">{unit}</span>}
      </p>
      {hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
    </div>
  );
}
