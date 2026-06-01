import json
from json import JSONDecodeError
from typing import Any

from openai import APIConnectionError, APIError, APITimeoutError, AsyncOpenAI, OpenAIError
from pydantic import ValidationError

from app.core.config import settings
from app.models.schemas import AnalyzeQueryRequest, AnalyzeQueryResponse, ExecutionPlanAnalysis, QueryIssue


SYSTEM_PROMPT = """You are a senior Microsoft SQL Server performance tuning expert.
Analyze T-SQL queries for real-world SQL Server performance problems.

Return exactly one JSON object that matches the provided schema. Do not include Markdown, comments, trailing commas, or explanatory text outside JSON.

Use deterministic scoring:
- Start performance_score at 100.
- Subtract 20-35 for critical issues, 10-20 for high issues, 5-10 for medium issues, 1-5 for low issues, and 0 for info.
- Clamp performance_score between 0 and 100.
- estimated_gain_percent must be 0-100 and should reflect practical improvement after applying the recommendations.
- confidence_score must be 0.0-1.0 for every issue.

Use issue_type values exactly from the schema. Be practical: preserve query intent, avoid invented schema details, and call out assumptions."""


def _response_json_schema() -> dict[str, Any]:
    issue_types = [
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
    severity_levels = ["info", "low", "medium", "high", "critical"]

    return {
        "name": "sql_server_query_analysis",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "summary": {
                    "type": "string",
                    "description": "Concise expert summary of the SQL Server performance analysis.",
                },
                "performance_score": {
                    "type": "integer",
                    "description": "Estimated SQL Server performance score where 100 means no obvious tuning problems.",
                },
                "optimized_sql": {
                    "type": ["string", "null"],
                    "description": "Clean T-SQL only, with no Markdown fences or prose.",
                },
                "issues": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "issue_type": {
                                "type": "string",
                                "enum": issue_types,
                            },
                            "severity": {
                                "type": "string",
                                "enum": severity_levels,
                            },
                            "confidence_score": {
                                "type": "number",
                                "description": "Confidence in this issue from 0.0 to 1.0.",
                            },
                            "message": {
                                "type": "string",
                            },
                            "recommendation": {
                                "type": ["string", "null"],
                            },
                        },
                        "required": ["issue_type", "severity", "confidence_score", "message", "recommendation"],
                    },
                },
                "estimated_impact": {
                    "type": ["string", "null"],
                    "description": "Expected impact and caveats based on available schema and query context.",
                },
                "estimated_gain_percent": {
                    "type": ["number", "null"],
                    "description": "Estimated percent improvement if recommendations are applied.",
                },
                "execution_plan": {
                    "type": "null",
                    "description": "Set to null. Deterministic execution plan analysis is merged by the API.",
                },
            },
            "required": [
                "summary",
                "performance_score",
                "optimized_sql",
                "issues",
                "estimated_impact",
                "estimated_gain_percent",
                "execution_plan",
            ],
        },
    }


class OpenAISQLAnalyzer:
    def __init__(self, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key, timeout=25.0) if api_key else None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def analyze(
        self,
        request: AnalyzeQueryRequest,
        rule_issues: list[QueryIssue] | None = None,
        execution_plan: ExecutionPlanAnalysis | None = None,
    ) -> AnalyzeQueryResponse:
        if self.client is None:
            return _error_response(
                request=request,
                message="OpenAI API key is not configured.",
                recommendation="Set OPENAI_API_KEY to enable AI query analysis.",
            )

        lang_instruction = (
            "IMPORTANT: Write ALL text fields (summary, message, recommendation, estimated_impact) in Turkish (Türkçe). Keep SQL keywords and identifiers in English."
            if request.lang == "tr"
            else "Write all text fields in English."
        )
        try:
            completion = await self.client.chat.completions.create(
                model=self.model,
                temperature=0.1,
                response_format={
                    "type": "json_schema",
                    "json_schema": _response_json_schema(),
                },
                messages=[
                    {"role": "system", "content": f"{SYSTEM_PROMPT}\n\n{lang_instruction}"},
                    {"role": "user", "content": _build_user_prompt(request, rule_issues or [], execution_plan)},
                ],
            )
        except (APITimeoutError, APIConnectionError) as exc:
            return _error_response(
                request=request,
                message="OpenAI request timed out or could not connect.",
                recommendation="Check network connectivity and retry the analysis.",
                detail=str(exc),
            )
        except APIError as exc:
            return _error_response(
                request=request,
                message="OpenAI API returned an error.",
                recommendation="Verify the API key, model access, and request payload, then retry.",
                detail=str(exc),
            )
        except OpenAIError as exc:
            return _error_response(
                request=request,
                message="OpenAI SDK failed while analyzing the query.",
                recommendation="Retry the request or inspect application logs for provider details.",
                detail=str(exc),
            )

        content = completion.choices[0].message.content if completion.choices else None
        if not content:
            return _error_response(
                request=request,
                message="OpenAI returned an empty analysis.",
                recommendation="Retry the request. If it persists, simplify the SQL or schema context.",
            )

        return _parse_ai_response(content, request)


def _build_user_prompt(
    request: AnalyzeQueryRequest,
    rule_issues: list[QueryIssue],
    execution_plan: ExecutionPlanAnalysis | None,
) -> str:
    dialect = request.dialect or "Microsoft SQL Server / T-SQL"
    schema_context = request.schema_context or "No schema, index, cardinality, or execution-plan context was provided."
    rule_findings = _format_rule_findings(rule_issues)
    plan_findings = _format_execution_plan(execution_plan)

    return f"""Analyze this SQL query for Microsoft SQL Server performance tuning.
If the supplied dialect differs from SQL Server, still optimize for SQL Server and mention the dialect assumption in the summary.

Requested dialect: {dialect}

Schema / index / row-count / execution-plan context:
{schema_context}

Deterministic rule-engine findings already detected before AI analysis:
{rule_findings}

Execution plan summary already parsed before AI analysis:
{plan_findings}

SQL query:
```sql
{request.sql}
```

Required JSON fields:
- summary: concise expert summary
- performance_score: integer from 0 to 100
- optimized_sql: rewritten SQL Server query, or the original query if no safe rewrite is possible
- issues: array of objects with issue_type, severity, confidence_score, message, and recommendation
- estimated_impact: expected performance impact with caveats
- estimated_gain_percent: number from 0 to 100, or null only when impact cannot be estimated

Issue checklist:
- issue_type="select_star": Flag SELECT * when the projection is not explicit.
- issue_type="year_function_in_where": Flag YEAR() in WHERE.
- issue_type="nolock_hint": Flag NOLOCK table hints.
- issue_type="cursor_usage": Flag CURSOR usage.
- issue_type="cross_join": Flag CROSS JOIN Cartesian products.
- issue_type="like_leading_wildcard": Flag LIKE '%value%' patterns.
- issue_type="distinct_misuse": Flag DISTINCT when it may mask join or predicate problems.
- issue_type="order_by_without_top": Flag ORDER BY without TOP/OFFSET/FETCH when it may sort an unnecessarily large result.
- issue_type="scalar_function_predicate": Flag scalar functions in predicates.
- issue_type="non_sargable_predicate": Flag LIKE with a leading wildcard, implicit conversions, OR patterns that prevent seeks, calculations on columns, and broad date filtering.
- issue_type="function_on_indexed_column": Flag functions on indexed columns when schema context says or implies the column is indexed.
- issue_type="missing_index": Recommend indexes for selective WHERE, JOIN, GROUP BY, or ORDER BY columns when justified by the query and context.
- issue_type="unnecessary_join": Flag joins that do not contribute filtering, projection, aggregation, or referential checks.
- issue_type="bad_filtering": Flag predicates that are too broad, late, optional-parameter style, or likely to scan large rowsets.
- issue_type="execution_plan": Use for execution-plan concerns that do not fit a more specific plan issue type.
- issue_type="table_scan": Table Scan operators.
- issue_type="index_scan": Index Scan or Clustered Index Scan operators.
- issue_type="key_lookup": Key Lookup or RID Lookup operators.
- issue_type="sort_warning": Sort operators or sort spills.
- issue_type="hash_match_overuse": Excessive Hash Match operators.
- issue_type="spool_operator": Table, Index, Row Count, or Window Spool operators.
- issue_type="parallelism_issue": Parallelism exchanges, exchange spills, or skew concerns.
- issue_type="tempdb_spill": Hash, sort, exchange, or other tempdb spills.
- Use issue_type="query_rewrite", "statistics", "parameter_sniffing", "execution_plan", or "other" only when more specific than the required checklist.

Severity levels:
- info: observation only
- low: minor maintainability or small performance concern
- medium: likely measurable inefficiency
- high: likely scan, expensive join, or poor cardinality problem
- critical: severe production risk or clearly catastrophic pattern

optimized_sql rules:
- Return clean SQL only, no Markdown fences, no comments explaining the rewrite, and no prose.
- Preserve the query's output semantics.
- If a safe rewrite is not possible without more schema context, return the original SQL.

Merge rules:
- Use the deterministic findings as known facts.
- Prefer returning only additional AI-generated issues not already covered by deterministic findings; the API will merge deterministic issues after the AI response.
- Do not create duplicate issues for the same issue_type unless the AI issue adds a materially different SQL Server insight.
- performance_score and estimated_gain_percent must account for both deterministic findings and any additional AI findings.
- Add AI-only insights for missing indexes, execution-plan risks, statistics, parameter sniffing, or safer rewrites when supported by the query and context.
- Do not request raw .sqlplan XML; rely on the compact parsed plan summary.

Focus on SQL Server-specific performance analysis, including sargability, indexing strategy, join necessity, filtering quality, and functions applied to indexed columns."""


def _parse_ai_response(content: str, request: AnalyzeQueryRequest) -> AnalyzeQueryResponse:
    cleaned = _strip_json_markdown(content)
    try:
        return AnalyzeQueryResponse.model_validate_json(cleaned)
    except (ValidationError, ValueError):
        try:
            parsed = json.loads(_extract_json_object(cleaned))
            normalized = _normalize_response_payload(parsed, request)
            return AnalyzeQueryResponse.model_validate(normalized)
        except (JSONDecodeError, ValidationError, TypeError) as exc:
            return _error_response(
                request=request,
                message="OpenAI returned a response that could not be parsed as the expected JSON structure.",
                recommendation="Retry the request. If it persists, inspect the provider response format.",
                detail=str(exc),
            )


def _format_rule_findings(rule_issues: list[QueryIssue]) -> str:
    if not rule_issues:
        return "None."

    compact_issues = [
        {
            "issue_type": issue.issue_type,
            "severity": issue.severity,
            "confidence_score": issue.confidence_score,
            "message": issue.message,
        }
        for issue in rule_issues
    ]
    return json.dumps(compact_issues, ensure_ascii=True)


def _format_execution_plan(execution_plan: ExecutionPlanAnalysis | None) -> str:
    if execution_plan is None:
        return "None."

    compact_plan = {
        "summary": execution_plan.summary,
        "plan_score": execution_plan.plan_score,
        "statement_count": execution_plan.statement_count,
        "estimated_subtree_cost": execution_plan.estimated_subtree_cost,
        "metrics": [metric.model_dump() for metric in execution_plan.metrics],
        "issues": [
            {
                "issue_type": issue.issue_type,
                "severity": issue.severity,
                "confidence_score": issue.confidence_score,
                "message": issue.message,
            }
            for issue in execution_plan.issues
        ],
    }
    return json.dumps(compact_plan, ensure_ascii=True)


def _strip_json_markdown(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```json"):
        return stripped.removeprefix("```json").removesuffix("```").strip()
    if stripped.startswith("```"):
        return stripped.removeprefix("```").removesuffix("```").strip()
    return stripped


def _extract_json_object(content: str) -> str:
    first = content.find("{")
    last = content.rfind("}")
    if first == -1 or last == -1 or last <= first:
        return content
    return content[first : last + 1]


def _normalize_response_payload(payload: Any, request: AnalyzeQueryRequest) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise TypeError("OpenAI response JSON root must be an object.")

    issues = payload.get("issues") or []
    if not isinstance(issues, list):
        issues = []

    normalized_issues = [_normalize_issue(issue) for issue in issues if isinstance(issue, dict)]
    estimated_gain = _coerce_percent(payload.get("estimated_gain_percent"))

    return {
        "summary": str(payload.get("summary") or "SQL Server performance analysis completed."),
        "performance_score": _coerce_score(payload.get("performance_score"), normalized_issues),
        "optimized_sql": _clean_sql(payload.get("optimized_sql") or payload.get("optimized_query") or request.sql),
        "issues": normalized_issues,
        "estimated_impact": payload.get("estimated_impact") or payload.get("impact") or "Impact depends on data volume, indexes, and execution plan.",
        "estimated_gain_percent": estimated_gain,
        "execution_plan": None,
    }


def _normalize_issue(issue: dict[str, Any]) -> dict[str, Any]:
    message = str(issue.get("message") or issue.get("description") or "Potential SQL Server performance issue.")
    recommendation = issue.get("recommendation") or issue.get("fix")
    return {
        "issue_type": _normalize_issue_type(issue.get("issue_type") or issue.get("type") or message),
        "severity": _normalize_severity(issue.get("severity")),
        "confidence_score": _normalize_confidence(
            issue["confidence_score"] if "confidence_score" in issue else issue.get("confidence")
        ),
        "message": message,
        "recommendation": str(recommendation) if recommendation is not None else None,
    }


def _normalize_issue_type(value: Any) -> str:
    normalized = str(value or "").lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "select_*": "select_star",
        "select_star": "select_star",
        "select_all": "select_star",
        "year": "year_function_in_where",
        "year_in_where": "year_function_in_where",
        "year_function": "year_function_in_where",
        "nolock": "nolock_hint",
        "no_lock": "nolock_hint",
        "cursor": "cursor_usage",
        "crossjoin": "cross_join",
        "leading_wildcard_like": "like_leading_wildcard",
        "like_contains": "like_leading_wildcard",
        "distinct": "distinct_misuse",
        "order_by": "order_by_without_top",
        "scalar_function": "scalar_function_predicate",
        "function_predicate": "scalar_function_predicate",
        "non_sargable": "non_sargable_predicate",
        "nonsargable": "non_sargable_predicate",
        "non_sargable_where": "non_sargable_predicate",
        "missing_indexes": "missing_index",
        "index": "missing_index",
        "table_scans": "table_scan",
        "index_scans": "index_scan",
        "clustered_index_scan": "index_scan",
        "rid_lookup": "key_lookup",
        "lookup": "key_lookup",
        "sort": "sort_warning",
        "sort_spill": "sort_warning",
        "hash_match": "hash_match_overuse",
        "hash": "hash_match_overuse",
        "spool": "spool_operator",
        "parallelism": "parallelism_issue",
        "parallel": "parallelism_issue",
        "tempdb": "tempdb_spill",
        "spill": "tempdb_spill",
        "unneeded_join": "unnecessary_join",
        "unused_join": "unnecessary_join",
        "function_on_column": "function_on_indexed_column",
        "functions_on_indexed_columns": "function_on_indexed_column",
        "bad_filter": "bad_filtering",
        "poor_filtering": "bad_filtering",
    }
    valid = {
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
    }
    if normalized in valid:
        return normalized
    if normalized in aliases:
        return aliases[normalized]
    if "year" in normalized:
        return "year_function_in_where"
    if "nolock" in normalized or "no_lock" in normalized:
        return "nolock_hint"
    if "cursor" in normalized:
        return "cursor_usage"
    if "cross" in normalized and "join" in normalized:
        return "cross_join"
    if "like" in normalized and ("wildcard" in normalized or "leading" in normalized or "%" in normalized):
        return "like_leading_wildcard"
    if "distinct" in normalized:
        return "distinct_misuse"
    if "order" in normalized:
        return "order_by_without_top"
    if "scalar" in normalized:
        return "scalar_function_predicate"
    if "select" in normalized and "star" in normalized:
        return "select_star"
    if "sarg" in normalized:
        return "non_sargable_predicate"
    if "scan" in normalized and "table" in normalized:
        return "table_scan"
    if "scan" in normalized and "index" in normalized:
        return "index_scan"
    if "lookup" in normalized:
        return "key_lookup"
    if "sort" in normalized:
        return "sort_warning"
    if "hash" in normalized:
        return "hash_match_overuse"
    if "spool" in normalized:
        return "spool_operator"
    if "parallel" in normalized:
        return "parallelism_issue"
    if "spill" in normalized or "tempdb" in normalized:
        return "tempdb_spill"
    if "index" in normalized:
        return "missing_index"
    if "join" in normalized:
        return "unnecessary_join"
    if "function" in normalized:
        return "function_on_indexed_column"
    if "filter" in normalized or "where" in normalized:
        return "bad_filtering"
    return "other"


def _normalize_severity(value: Any) -> str:
    normalized = str(value or "medium").lower()
    aliases = {
        "warn": "medium",
        "warning": "medium",
        "moderate": "medium",
        "major": "high",
        "severe": "critical",
        "error": "critical",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized in {"info", "low", "medium", "high", "critical"}:
        return normalized
    return "medium"


def _normalize_confidence(value: Any) -> float:
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        return 0.7
    return max(0.0, min(1.0, confidence))


def _coerce_score(value: Any, issues: list[dict[str, Any]]) -> int:
    try:
        score = int(round(float(value)))
    except (TypeError, ValueError):
        penalties = {"info": 0, "low": 3, "medium": 8, "high": 15, "critical": 25}
        score = 100 - sum(penalties.get(issue["severity"], 8) for issue in issues)
    return max(0, min(100, score))


def _coerce_percent(value: Any) -> float | None:
    if value is None:
        return None
    try:
        percent = float(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(100.0, percent))


def _clean_sql(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    if cleaned.startswith("```sql"):
        cleaned = cleaned.removeprefix("```sql").removesuffix("```").strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```").removesuffix("```").strip()
    return cleaned or None


def _error_response(
    request: AnalyzeQueryRequest,
    message: str,
    recommendation: str,
    detail: str | None = None,
) -> AnalyzeQueryResponse:
    issue_message = message if detail is None else f"{message} Detail: {detail}"
    return AnalyzeQueryResponse(
        summary=message,
        performance_score=0,
        optimized_sql=request.sql,
        issues=[
            QueryIssue(
                issue_type="provider_error",
                severity="critical",
                confidence_score=1.0,
                message=issue_message,
                recommendation=recommendation,
            )
        ],
        estimated_impact="unknown; AI analysis did not complete successfully",
        estimated_gain_percent=None,
    )


def get_openai_sql_analyzer() -> OpenAISQLAnalyzer:
    return OpenAISQLAnalyzer(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
    )
