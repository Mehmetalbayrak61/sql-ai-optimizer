export type IssueType =
  | "select_star"
  | "year_function_in_where"
  | "nolock_hint"
  | "cursor_usage"
  | "cross_join"
  | "like_leading_wildcard"
  | "distinct_misuse"
  | "order_by_without_top"
  | "scalar_function_predicate"
  | "non_sargable_predicate"
  | "missing_index"
  | "unnecessary_join"
  | "function_on_indexed_column"
  | "bad_filtering"
  | "query_rewrite"
  | "statistics"
  | "parameter_sniffing"
  | "execution_plan"
  | "table_scan"
  | "index_scan"
  | "key_lookup"
  | "sort_warning"
  | "hash_match_overuse"
  | "spool_operator"
  | "parallelism_issue"
  | "tempdb_spill"
  | "provider_error"
  | "other";

export type SeverityLevel = "info" | "low" | "medium" | "high" | "critical";

export type QueryIssue = {
  issue_type: IssueType;
  severity: SeverityLevel;
  confidence_score: number;
  message: string;
  recommendation: string | null;
};

export type AnalyzeQueryRequest = {
  sql: string;
  dialect?: string;
  schema_context?: string;
  execution_plan_xml?: string;
  lang?: "en" | "tr";
};

export type ExecutionPlanMetric = {
  label: string;
  value: number | string;
  severity: SeverityLevel;
};

export type ExecutionPlanAnalysis = {
  summary: string;
  plan_score: number;
  statement_count: number;
  estimated_subtree_cost: number | null;
  issues: QueryIssue[];
  metrics: ExecutionPlanMetric[];
};

export type AnalyzeQueryResponse = {
  history_id: number | null;
  summary: string;
  performance_score: number;
  optimized_sql: string | null;
  issues: QueryIssue[];
  estimated_impact: string | null;
  estimated_gain_percent: number | null;
  execution_plan: ExecutionPlanAnalysis | null;
};

export type QueryHistoryListItem = {
  id: number;
  sql_query: string;
  performance_score: number;
  estimated_gain_percent: number | null;
  issue_count: number;
  summary: string;
  created_at: string;
};

export type ConnectionSettings = {
  server: string;
  database: string;
  username?: string;
  password?: string;
  windows_auth?: boolean;
  port?: number;
  timeout?: number;
};

export type ConnectionTestResponse = {
  success: boolean;
  message: string;
  server_version: string | null;
  database: string | null;
};

export type ExecuteQueryRequest = ConnectionSettings & {
  sql: string;
  max_rows?: number;
};

export type ExecuteQueryResponse = {
  columns: string[];
  rows: (string | number | boolean | null)[][];
  row_count: number;
  truncated: boolean;
  elapsed_ms: number;
};

export type QueryHistoryItem = {
  id: number;
  sql_query: string;
  performance_score: number;
  estimated_gain_percent: number | null;
  issues: QueryIssue[];
  summary: string;
  optimized_sql: string | null;
  created_at: string;
  response: AnalyzeQueryResponse;
};
