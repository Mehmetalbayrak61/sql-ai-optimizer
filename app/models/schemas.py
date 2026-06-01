from typing import Literal

from pydantic import BaseModel, Field, field_validator


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["ok"])


class AnalyzeQueryRequest(BaseModel):
    sql: str = Field(..., min_length=1, examples=["SELECT * FROM users WHERE email = 'a@example.com';"])
    dialect: str | None = Field(default=None, examples=["sqlserver"])
    schema_context: str | None = Field(
        default=None,
        description="Optional database schema, indexes, row counts, or execution-plan context.",
    )
    execution_plan_xml: str | None = Field(
        default=None,
        description="Optional SQL Server .sqlplan XML content to merge into analysis.",
    )
    lang: Literal["en", "tr"] = Field(default="en", description="Response language for messages and summaries.")


IssueType = Literal[
    "select_star",
    "year_function_in_where",
    "nolock_hint",
    "cursor_usage",
    "cross_join",
    "like_leading_wildcard",
    "distinct_misuse",
    "order_by_without_top",
    "scalar_function_predicate",
    "non_sargable_predicate",
    "missing_index",
    "unnecessary_join",
    "function_on_indexed_column",
    "bad_filtering",
    "query_rewrite",
    "statistics",
    "parameter_sniffing",
    "execution_plan",
    "table_scan",
    "index_scan",
    "key_lookup",
    "sort_warning",
    "hash_match_overuse",
    "spool_operator",
    "parallelism_issue",
    "tempdb_spill",
    "provider_error",
    "other",
]

SeverityLevel = Literal["info", "low", "medium", "high", "critical"]


class QueryIssue(BaseModel):
    issue_type: IssueType = Field(..., examples=["non_sargable_predicate"])
    severity: SeverityLevel = Field(..., examples=["medium", "high", "critical"])
    confidence_score: float = Field(
        default=0.75,
        ge=0,
        le=1,
        description="Confidence in this issue from 0.0 to 1.0.",
        examples=[0.92],
    )
    message: str
    recommendation: str | None = None


class ExecutionPlanMetric(BaseModel):
    label: str
    value: int | float | str
    severity: SeverityLevel = "info"


class ExecutionPlanAnalysis(BaseModel):
    summary: str
    plan_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Estimated SQL Server execution plan health score.",
        examples=[76],
    )
    statement_count: int = Field(default=0, ge=0)
    estimated_subtree_cost: float | None = Field(default=None, ge=0)
    issues: list[QueryIssue] = Field(default_factory=list)
    metrics: list[ExecutionPlanMetric] = Field(default_factory=list)


class AnalyzeQueryResponse(BaseModel):
    history_id: int | None = Field(default=None, description="Saved query history id when persistence is enabled.")
    summary: str
    performance_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Estimated SQL Server performance score where 100 means no obvious tuning problems.",
        examples=[72],
    )
    optimized_sql: str | None = Field(
        default=None,
        description="Clean T-SQL only, without Markdown fences or prose.",
    )
    issues: list[QueryIssue] = Field(default_factory=list)
    estimated_impact: str | None = None
    estimated_gain_percent: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Estimated percent improvement if recommendations are applied.",
        examples=[35.0],
    )
    execution_plan: ExecutionPlanAnalysis | None = None

    @field_validator("optimized_sql")
    @classmethod
    def clean_optimized_sql(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()
        if cleaned.startswith("```sql"):
            cleaned = cleaned.removeprefix("```sql").removesuffix("```").strip()
        elif cleaned.startswith("```"):
            cleaned = cleaned.removeprefix("```").removesuffix("```").strip()

        return cleaned or None


class QueryHistoryListItem(BaseModel):
    id: int
    sql_query: str
    performance_score: int
    estimated_gain_percent: float | None = None
    issue_count: int
    summary: str
    created_at: str


class QueryHistoryItem(BaseModel):
    id: int
    sql_query: str
    performance_score: int
    estimated_gain_percent: float | None = None
    issues: list[QueryIssue] = Field(default_factory=list)
    summary: str
    optimized_sql: str | None = None
    created_at: str
    response: AnalyzeQueryResponse
