import { useEffect, useState } from "react";
import { AlertTriangle, Info, ShieldCheck } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset, Profile } from "@/lib/types";
import { Card, ErrorBanner, Spinner } from "@/components/ui";
import { BarChartView } from "@/components/charts";
import { formatNumber, formatPct } from "@/lib/format";

const SEV_STYLE: Record<string, string> = {
  high: "bg-rose-50 text-rose-700 border-rose-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-slate-50 text-slate-600 border-slate-200",
  info: "bg-blue-50 text-blue-700 border-blue-200",
};

function scoreTone(score: number): string {
  if (score >= 85) return "text-emerald-600";
  if (score >= 65) return "text-amber-600";
  return "text-rose-600";
}

export default function ProfileTab({ dataset }: { dataset: Dataset }) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load(refresh = false) {
    setLoading(true);
    try {
      const { data } = await api.get<Profile>(`/datasets/${dataset.id}/profile`, {
        params: refresh ? { refresh: true } : {},
      });
      setProfile(data);
    } catch (err) {
      setError(extractError(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataset.id]);

  if (loading) return <Spinner label="Profiling dataset…" />;
  if (error) return <ErrorBanner message={error} />;
  if (!profile) return null;

  const o = profile.overview;
  const missingData = profile.missing_by_column
    .slice(0, 12)
    .map((m) => ({ name: m.column, value: m.missing_count }));

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Data quality score">
          <div className="flex items-center gap-4">
            <div className={`text-5xl font-bold ${scoreTone(profile.quality_score)}`}>
              {profile.quality_score}
            </div>
            <div className="text-sm text-slate-500">
              <p className="flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-emerald-500" /> out of 100
              </p>
              <p>{profile.quality_issues.length} issue(s) detected</p>
            </div>
          </div>
          <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-brand-600"
              style={{ width: `${Math.max(profile.quality_score, 3)}%` }}
            />
          </div>
        </Card>

        <Card title="Overview" className="lg:col-span-2">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            {[
              ["Rows", formatNumber(o.row_count)],
              ["Columns", formatNumber(o.column_count)],
              ["Missing cells", formatNumber(o.total_missing)],
              ["Missing %", formatPct(o.missing_pct, 2)],
              ["Duplicate rows", formatNumber(o.duplicate_rows)],
              ["Numeric cols", formatNumber(o.numeric_columns)],
              ["Categorical cols", formatNumber(o.categorical_columns)],
              ["Datetime cols", formatNumber(o.datetime_columns)],
            ].map(([k, v]) => (
              <div key={k} className="rounded-lg bg-slate-50 p-3">
                <p className="text-xs text-slate-400">{k}</p>
                <p className="mt-0.5 font-semibold text-slate-800">{v}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {profile.quality_issues.length > 0 && (
        <Card title="Quality issues">
          <ul className="space-y-2">
            {profile.quality_issues.map((iss, i) => (
              <li
                key={i}
                className={`flex items-start gap-3 rounded-lg border px-3 py-2 text-sm ${SEV_STYLE[iss.severity] ?? SEV_STYLE.low}`}
              >
                {iss.severity === "info" ? (
                  <Info className="mt-0.5 h-4 w-4 shrink-0" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                )}
                <span>
                  <span className="font-medium uppercase">{iss.category}</span> — {iss.message}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Missing values" subtitle="Top columns by missing count">
          {missingData.length ? (
            <BarChartView data={missingData} color="#f59e0b" />
          ) : (
            <p className="py-8 text-center text-sm text-slate-400">
              No missing values detected.
            </p>
          )}
        </Card>

        <Card title="Outliers" subtitle="IQR method per numeric column">
          {profile.outliers.length ? (
            <div className="overflow-auto max-h-80">
              <table className="min-w-full text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Column</th>
                    <th className="px-3 py-2">Count</th>
                    <th className="px-3 py-2">%</th>
                    <th className="px-3 py-2">Bounds</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {profile.outliers.map((ou) => (
                    <tr key={ou.column}>
                      <td className="px-3 py-2 font-medium text-slate-700">{ou.column}</td>
                      <td className="px-3 py-2">{formatNumber(ou.outlier_count)}</td>
                      <td className="px-3 py-2">{formatPct(ou.outlier_pct, 2)}</td>
                      <td className="px-3 py-2 text-xs text-slate-500">
                        [{formatNumber(ou.lower_bound, 2)}, {formatNumber(ou.upper_bound, 2)}]
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="py-8 text-center text-sm text-slate-400">No outliers detected.</p>
          )}
        </Card>
      </div>

      <Card title="Column profiles" subtitle={`${profile.columns.length} columns`}>
        <div className="overflow-auto max-h-[560px]">
          <table className="min-w-full text-sm">
            <thead className="sticky top-0 bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Column</th>
                <th className="px-3 py-2">Kind</th>
                <th className="px-3 py-2">Missing</th>
                <th className="px-3 py-2">Unique</th>
                <th className="px-3 py-2">Stats / Top values</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {profile.columns.map((c) => (
                <tr key={c.name} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-medium text-slate-700">
                    {c.name}
                    {c.is_identifier && (
                      <span className="ml-2 badge bg-purple-50 text-purple-600">id</span>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <span className="badge bg-slate-100 text-slate-600">{c.kind}</span>
                  </td>
                  <td className="px-3 py-2">
                    {c.missing_count}
                    <span className="text-slate-400"> ({formatPct(c.missing_pct, 1)})</span>
                  </td>
                  <td className="px-3 py-2">{formatNumber(c.unique_count)}</td>
                  <td className="px-3 py-2 text-xs text-slate-500">
                    {c.kind === "numeric" ? (
                      <>
                        min {formatNumber(c.min, 2)} · mean {formatNumber(c.mean, 2)} · max{" "}
                        {formatNumber(c.max, 2)}
                      </>
                    ) : c.top_values?.length ? (
                      c.top_values
                        .slice(0, 3)
                        .map((t) => `${t.value} (${t.count})`)
                        .join(", ")
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {profile.correlation.columns.length > 1 && (
        <Card title="Correlation matrix" subtitle="Pearson r across numeric columns">
          <div className="overflow-auto">
            <table className="text-xs">
              <thead>
                <tr>
                  <th className="p-1"></th>
                  {profile.correlation.columns.map((c) => (
                    <th key={c} className="max-w-[80px] truncate p-1 text-slate-500" title={c}>
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {profile.correlation.matrix.map((row, i) => (
                  <tr key={i}>
                    <td className="max-w-[120px] truncate p-1 pr-2 text-right font-medium text-slate-600" title={profile.correlation.columns[i]}>
                      {profile.correlation.columns[i]}
                    </td>
                    {row.map((v, j) => (
                      <td
                        key={j}
                        className="p-1 text-center"
                        style={{
                          backgroundColor: `rgba(53,96,240,${Math.abs(v) * 0.85})`,
                          color: Math.abs(v) > 0.5 ? "white" : "#334155",
                        }}
                        title={`${profile.correlation.columns[i]} × ${profile.correlation.columns[j]}: ${v}`}
                      >
                        {v.toFixed(2)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
