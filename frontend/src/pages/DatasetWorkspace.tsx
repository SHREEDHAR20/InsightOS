import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  BarChart3,
  Bot,
  Eraser,
  FileSpreadsheet,
  FileText,
  Search,
  ArrowLeft,
} from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { ErrorBanner, PageHeader, Spinner, StatusBadge } from "@/components/ui";
import { formatNumber } from "@/lib/format";
import OverviewTab from "./workspace/OverviewTab";
import ProfileTab from "./workspace/ProfileTab";
import CleaningTab from "./workspace/CleaningTab";
import AnalyticsTab from "./workspace/AnalyticsTab";
import ChartsTab from "./workspace/ChartsTab";
import CopilotTab from "./workspace/CopilotTab";
import ReportsTab from "./workspace/ReportsTab";

type TabId = "overview" | "profile" | "clean" | "analytics" | "charts" | "copilot" | "reports";

const TABS: { id: TabId; label: string; icon: typeof Search }[] = [
  { id: "overview", label: "Overview", icon: FileSpreadsheet },
  { id: "profile", label: "Profiling", icon: Search },
  { id: "clean", label: "Cleaning", icon: Eraser },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
  { id: "charts", label: "Charts", icon: BarChart3 },
  { id: "copilot", label: "Copilot", icon: Bot },
  { id: "reports", label: "Reports", icon: FileText },
];

export default function DatasetWorkspace() {
  const { datasetId = "" } = useParams();
  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [tab, setTab] = useState<TabId>("overview");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function reload() {
    try {
      const { data } = await api.get<Dataset>(`/datasets/${datasetId}`);
      setDataset(data);
    } catch (err) {
      setError(extractError(err));
    }
  }

  useEffect(() => {
    (async () => {
      await reload();
      setLoading(false);
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasetId]);

  if (loading) return <Spinner label="Loading dataset…" />;
  if (error || !dataset)
    return (
      <div>
        <ErrorBanner message={error || "Dataset not found."} />
        <Link to="/app/datasets" className="btn-secondary mt-4">
          <ArrowLeft className="h-4 w-4" /> Back to datasets
        </Link>
      </div>
    );

  return (
    <div>
      <Link to="/app/datasets" className="mb-3 inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-700">
        <ArrowLeft className="h-3.5 w-3.5" /> Datasets
      </Link>
      <PageHeader
        title={dataset.name}
        subtitle={`${formatNumber(dataset.row_count)} rows · ${dataset.column_count} columns · ${dataset.original_filename}`}
        actions={<StatusBadge status={dataset.status} />}
      />

      <div className="mb-6 flex flex-wrap gap-1 border-b border-slate-200">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`-mb-px flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors ${
              tab === id
                ? "border-brand-600 text-brand-700"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {tab === "overview" && <OverviewTab dataset={dataset} />}
      {tab === "profile" && <ProfileTab dataset={dataset} />}
      {tab === "clean" && <CleaningTab dataset={dataset} onChanged={reload} />}
      {tab === "analytics" && <AnalyticsTab dataset={dataset} />}
      {tab === "charts" && <ChartsTab dataset={dataset} />}
      {tab === "copilot" && <CopilotTab dataset={dataset} />}
      {tab === "reports" && <ReportsTab dataset={dataset} />}
    </div>
  );
}
