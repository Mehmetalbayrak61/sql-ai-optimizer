import type { IssueType, SeverityLevel } from "@/lib/types";

export const ruleIssueTypes = new Set<IssueType>([
  "select_star",
  "year_function_in_where",
  "nolock_hint",
  "cursor_usage",
  "cross_join",
  "like_leading_wildcard",
  "distinct_misuse",
  "order_by_without_top",
  "scalar_function_predicate",
]);

export const executionPlanIssueTypes = new Set<IssueType>([
  "execution_plan",
  "table_scan",
  "index_scan",
  "key_lookup",
  "missing_index",
  "sort_warning",
  "hash_match_overuse",
  "spool_operator",
  "parallelism_issue",
  "tempdb_spill",
]);

export const severityRank: Record<SeverityLevel, number> = {
  critical: 5,
  high: 4,
  medium: 3,
  low: 2,
  info: 1,
};

export function formatIssueType(issueType: string) {
  return issueType
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}
