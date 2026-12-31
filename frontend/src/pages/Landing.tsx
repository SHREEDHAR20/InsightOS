import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Bot,
  Database,
  Eraser,
  FileSpreadsheet,
  LineChart,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/store/auth";

const FEATURES = [
  {
    icon: Database,
    title: "Any dataset",
    text: "Upload CSV or Excel from any domain. InsightOS profiles it automatically.",
  },
  {
    icon: Search,
    title: "Automatic profiling",
    text: "Types, missing values, outliers, correlations and a data-quality score.",
  },
  {
    icon: Eraser,
    title: "Cleaning engine",
    text: "Deterministic, previewable operations with a full lineage log.",
  },
  {
    icon: BarChart3,
    title: "Business KPIs",
    text: "Documented, deterministic metrics — never hallucinated by an LLM.",
  },
  {
    icon: LineChart,
    title: "Visualizations",
    text: "Suggested charts and an interactive BI dashboard, ready to explore.",
  },
  {
    icon: Bot,
    title: "AI Copilot",
    text: "Ask in natural language. Answers run through a controlled query layer.",
  },
];

const MODULES = [
  "User authentication",
  "Dataset upload & management",
  "Automatic profiling",
  "Data cleaning",
  "Business analytics & KPIs",
  "Visualization engine",
  "Interactive dashboard",
  "AI BI Copilot",
  "ML & advanced insights",
  "Report generation",
  "Analysis history",
];

export default function Landing() {
  const { user } = useAuth();
  return (
    <div className="min-h-screen bg-white">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
            <Sparkles className="h-5 w-5" />
          </div>
          <span className="font-semibold text-slate-900">InsightOS</span>
        </div>
        <nav className="flex items-center gap-3">
          {user ? (
            <Link to="/app" className="btn-primary">
              Open workspace <ArrowRight className="h-4 w-4" />
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn-ghost">
                Sign in
              </Link>
              <Link to="/register" className="btn-primary">
                Get started
              </Link>
            </>
          )}
        </nav>
      </header>

      <section className="relative overflow-hidden">
        <div className="mx-auto max-w-7xl px-6 pb-16 pt-10">
          <div className="mx-auto max-w-3xl text-center">
            <span className="badge bg-brand-50 text-brand-700">
              <Sparkles className="h-3.5 w-3.5" /> AI-Powered Business Intelligence Copilot
            </span>
            <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
              Turn any spreadsheet into decisions.
            </h1>
            <p className="mt-5 text-lg text-slate-600">
              Upload a dataset and InsightOS profiles, cleans, analyzes and visualizes it —
              then answers your questions in plain English. Every number is computed
              deterministically; the AI only interprets.
            </p>
            <div className="mt-8 flex items-center justify-center gap-3">
              <Link to={user ? "/app" : "/register"} className="btn-primary px-6 py-3 text-base">
                Start analyzing <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
            <p className="mt-4 flex items-center justify-center gap-2 text-xs text-slate-400">
              <ShieldCheck className="h-4 w-4" /> No arbitrary AI code execution. Controlled query layer.
            </p>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 py-12">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="card p-5">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 font-semibold text-slate-800">{title}</h3>
              <p className="mt-1 text-sm text-slate-500">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="bg-slate-50 py-14">
        <div className="mx-auto max-w-7xl px-6">
          <h2 className="text-center text-2xl font-semibold text-slate-900">
            Eleven modules, one platform
          </h2>
          <div className="mx-auto mt-8 flex max-w-4xl flex-wrap justify-center gap-2.5">
            {MODULES.map((m) => (
              <span key={m} className="rounded-full border border-slate-200 bg-white px-4 py-2 text-sm text-slate-600">
                {m}
              </span>
            ))}
          </div>
        </div>
      </section>

      <footer className="mx-auto flex max-w-7xl items-center justify-between px-6 py-8 text-sm text-slate-400">
        <span>InsightOS</span>
        <span className="flex items-center gap-1.5">
          <FileSpreadsheet className="h-4 w-4" /> CSV · Excel · Parquet
        </span>
      </footer>
    </div>
  );
}
