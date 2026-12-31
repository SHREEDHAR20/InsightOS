// Shared API types mirroring the FastAPI schemas / responses.

export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export type DatasetStatus = "uploaded" | "profiled" | "cleaned" | string;

export interface Dataset {
  id: string;
  name: string;
  original_filename: string;
  file_type: string;
  size_bytes: number;
  row_count: number;
  column_count: number;
  status: DatasetStatus;
  is_demo: boolean;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface PreviewResponse {
  columns: string[];
  rows: Record<string, unknown>[];
  page: number;
  page_size: number;
  total_rows: number;
  total_pages: number;
}

export interface ColumnProfile {
  name: string;
  dtype: string;
  kind: "numeric" | "categorical" | "datetime" | "boolean";
  missing_count: number;
  missing_pct: number;
  unique_count: number;
  samples: unknown[];
  is_identifier?: boolean;
  min?: number | null;
  max?: number | null;
  mean?: number | null;
  median?: number | null;
  std?: number | null;
  q25?: number | null;
  q75?: number | null;
  top_values?: { value: string; count: number }[];
}

export interface QualityIssue {
  severity: "high" | "medium" | "low" | "info" | string;
  category: string;
  message: string;
  column?: string;
}

export interface Profile {
  overview: {
    row_count: number;
    column_count: number;
    duplicate_rows: number;
    duplicate_pct: number;
    total_missing: number;
    missing_pct: number;
    memory_bytes: number;
    numeric_columns: number;
    categorical_columns: number;
    datetime_columns: number;
  };
  columns: ColumnProfile[];
  missing_by_column: { column: string; missing_count: number; missing_pct: number }[];
  outliers: {
    column: string;
    method: string;
    outlier_count: number;
    outlier_pct: number;
    lower_bound: number;
    upper_bound: number;
  }[];
  identifier_columns: string[];
  datetime_columns: string[];
  numeric_columns: string[];
  categorical_columns: string[];
  correlation: { columns: string[]; matrix: number[][] };
  quality_score: number;
  quality_issues: QualityIssue[];
}

export interface QualityResponse {
  quality_score: number;
  quality_issues: QualityIssue[];
  missing_by_column: { column: string; missing_count: number; missing_pct: number }[];
  outliers: Profile["outliers"];
  overview: Profile["overview"];
}

export interface KPI {
  key: string;
  label: string;
  value: number | string;
  unit: string;
  definition: string;
  category: string;
}

export interface Insight {
  type: string;
  title: string;
  detail: string;
}

export interface NumericSummary {
  column: string;
  count: number;
  sum: number;
  mean: number;
  median: number;
  min: number;
  max: number;
  std: number;
  variance: number;
  percentiles: Record<string, number>;
  distribution: { bin: string; count: number }[];
}

export interface CategoricalSummary {
  column: string;
  unique_count: number;
  top_values: { value: string; count: number }[];
  other_count: number;
}

export interface TimeSeriesResult {
  date_column: string;
  metric: string | null;
  frequency: string;
  aggregation: string;
  series: { period: string; value: number }[];
  period_over_period_growth_pct: number | null;
}

export interface Roles {
  numeric: string[];
  categorical: string[];
  datetime: string[];
  revenue: string[];
  profit: string[];
  cost: string[];
  quantity: string[];
  discount: string[];
  order_id: string | null;
  customer_id: string | null;
  customer: string | null;
  product: string | null;
  segment: string | null;
  late: string | null;
  shipping: string[];
  geo: string[];
  group_candidates: string[];
  primary_date: string | null;
}

export interface FullAnalytics {
  roles: Roles;
  kpis: KPI[];
  insights: Insight[];
  numeric: Record<string, NumericSummary>;
  categorical: Record<string, CategoricalSummary>;
  time_series: TimeSeriesResult | null;
  correlation: { columns: string[]; matrix: number[][] };
}

export interface ChartSpec {
  chart_type: string;
  title?: string;
  x_label?: string;
  y_label?: string;
  data: { name: string; value: number; [k: string]: unknown }[];
  series?: { name: string; value: number }[];
  [k: string]: unknown;
}

export interface ChartRequest {
  chart_type: string;
  x?: string | null;
  y?: string | null;
  aggregation: string;
  title?: string | null;
  top_n?: number;
  filters?: { column: string; op: string; value: unknown }[];
}

export interface ChatResponse {
  conversation_id: number;
  answer: string;
  plan: Record<string, unknown>;
  result: Record<string, unknown>;
  chart: ChartSpec | null;
  used_llm: boolean;
  reasoning: string;
}

export interface Conversation {
  id: number;
  dataset_id: string;
  title: string;
  created_at: string;
}

export interface ConversationDetail {
  id: number;
  dataset_id: string;
  title: string;
  messages: {
    id: number;
    role: string;
    content: string;
    payload: Record<string, unknown>;
    created_at: string;
  }[];
}

export interface Report {
  id: number;
  dataset_id: string;
  title: string;
  report_type: string;
  size_bytes: number;
  created_at: string;
}

export interface CleaningOperationSpec {
  type: string;
  params: Record<string, unknown>;
}

export interface CleaningResult {
  applied: boolean;
  operations: {
    type: string;
    params: Record<string, unknown>;
    description: string;
    rows_before: number;
    rows_after: number;
    cols_before: number;
    cols_after: number;
  }[];
  before: CleaningSummary;
  after: CleaningSummary;
  diff: {
    rows_removed: number;
    columns_removed: number;
    missing_removed: number;
    duplicates_removed: number;
  };
}

export interface CleaningSummary {
  row_count: number;
  column_count: number;
  missing_values: number;
  duplicate_rows: number;
  columns: string[];
}

export interface CleaningHistoryEntry {
  id: number;
  operation_type: string;
  description: string;
  rows_before: number;
  rows_after: number;
  cols_before: number;
  cols_after: number;
  created_at: string;
}
