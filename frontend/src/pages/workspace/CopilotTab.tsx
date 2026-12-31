import { Card } from "@/components/ui";
import { ChatPanel } from "@/components/ChatPanel";
import type { Dataset } from "@/lib/types";

export default function CopilotTab({ dataset }: { dataset: Dataset }) {
  return (
    <Card title="AI Business Intelligence Copilot" subtitle={`Dataset: ${dataset.name}`}>
      <ChatPanel datasetId={dataset.id} />
    </Card>
  );
}
