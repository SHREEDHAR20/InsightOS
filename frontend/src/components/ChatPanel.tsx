import { useEffect, useRef, useState } from "react";
import { Bot, CornerDownLeft, Sparkles, User } from "lucide-react";
import { api, extractError } from "@/lib/api";
import type { ChatResponse } from "@/lib/types";
import { ChartRenderer } from "@/components/ChartRenderer";
import { ErrorBanner, Spinner } from "@/components/ui";

interface Turn {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

export function ChatPanel({ datasetId }: { datasetId: string }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setTurns([]);
    setConversationId(null);
    api
      .get<{ questions: string[] }>(`/ai/datasets/${datasetId}/suggested-questions`)
      .then((r) => setSuggestions(r.data.questions))
      .catch(() => setSuggestions([]));
  }, [datasetId]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns, busy]);

  async function ask(question: string) {
    if (!question.trim() || busy) return;
    setError(null);
    setInput("");
    setTurns((t) => [...t, { role: "user", content: question }]);
    setBusy(true);
    try {
      const { data } = await api.post<ChatResponse>("/ai/chat", {
        dataset_id: datasetId,
        question,
        conversation_id: conversationId,
      });
      setConversationId(data.conversation_id);
      setTurns((t) => [...t, { role: "assistant", content: data.answer, response: data }]);
    } catch (err) {
      setError(extractError(err));
      setTurns((t) => [...t, { role: "assistant", content: "Something went wrong. Please try again." }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex h-[640px] flex-col">
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto pr-1">
        {turns.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
              <Bot className="h-6 w-6" />
            </div>
            <h3 className="mt-3 font-medium text-slate-700">Ask about your data</h3>
            <p className="mt-1 max-w-md text-sm text-slate-500">
              The copilot turns your question into a validated query over the dataset. It never
              writes or runs code, and never sees raw rows.
            </p>
            {suggestions.length > 0 && (
              <div className="mt-5 flex max-w-lg flex-wrap justify-center gap-2">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600 hover:border-brand-400 hover:text-brand-700"
                    onClick={() => ask(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {turns.map((t, i) => (
          <div key={i} className={`flex gap-3 ${t.role === "user" ? "justify-end" : ""}`}>
            {t.role === "assistant" && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-50 text-brand-600">
                <Bot className="h-4 w-4" />
              </div>
            )}
            <div className={`max-w-[80%] ${t.role === "user" ? "order-1" : ""}`}>
              <div
                className={`rounded-2xl px-4 py-2.5 text-sm ${
                  t.role === "user"
                    ? "bg-brand-600 text-white"
                    : "border border-slate-200 bg-white text-slate-700"
                }`}
              >
                {t.content}
              </div>
              {t.response?.chart && (
                <div className="mt-3 rounded-xl border border-slate-200 bg-white p-3">
                  <p className="mb-2 text-xs font-medium text-slate-500">
                    {t.response.chart.title}
                  </p>
                  <ChartRenderer spec={t.response.chart} />
                </div>
              )}
              {t.response && (
                <p className="mt-1.5 flex items-center gap-1 text-[11px] text-slate-400">
                  <Sparkles className="h-3 w-3" />
                  {t.response.used_llm ? "LLM-assisted" : "Deterministic"} · op:{" "}
                  {String(t.response.plan?.operation ?? "—")}
                </p>
              )}
            </div>
            {t.role === "user" && (
              <div className="order-2 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-600">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}

        {busy && <Spinner label="Analyzing…" />}
      </div>

      <ErrorBanner message={error} />

      <form
        className="mt-4 flex items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          void ask(input);
        }}
      >
        <input
          className="input flex-1"
          placeholder="e.g. Which region has the highest sales?"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button className="btn-primary" disabled={busy || !input.trim()}>
          <CornerDownLeft className="h-4 w-4" /> Ask
        </button>
      </form>
    </div>
  );
}
