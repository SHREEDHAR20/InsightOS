import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bot, Database } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { Dataset } from "@/lib/types";
import { Card, EmptyState, ErrorBanner, PageHeader, Spinner } from "@/components/ui";
import { ChatPanel } from "@/components/ChatPanel";

export default function Copilot() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get<Dataset[]>("/datasets");
        setDatasets(data);
        if (data.length) setSelected(data[0].id);
      } catch (err) {
        setError(extractError(err));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <Spinner />;

  return (
    <div>
      <PageHeader
        title="AI Copilot"
        subtitle="Ask questions in plain English. Answers come from a controlled, validated query layer."
      />
      <ErrorBanner message={error} />

      {datasets.length === 0 ? (
        <Card>
          <EmptyState
            title="No datasets available"
            description="Upload a dataset first to start asking questions."
            icon={<Database className="h-10 w-10" />}
            action={<Link to="/app/datasets" className="btn-primary mt-2">Go to datasets</Link>}
          />
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
          <Card title="Datasets">
            <div className="space-y-1">
              {datasets.map((d) => (
                <button
                  key={d.id}
                  className={`w-full rounded-lg px-3 py-2 text-left text-sm transition-colors ${
                    selected === d.id ? "bg-brand-50 text-brand-700" : "text-slate-600 hover:bg-slate-100"
                  }`}
                  onClick={() => setSelected(d.id)}
                >
                  <span className="block truncate font-medium">{d.name}</span>
                  <span className="text-xs text-slate-400">{d.row_count.toLocaleString()} rows</span>
                </button>
              ))}
            </div>
          </Card>

          <Card
            title="Conversation"
            subtitle={datasets.find((d) => d.id === selected)?.name}
          >
            {selected ? (
              <ChatPanel datasetId={selected} />
            ) : (
              <EmptyState title="Select a dataset" icon={<Bot className="h-9 w-9" />} />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
