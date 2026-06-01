import asyncio
import logging
from functools import lru_cache

from app.ai.openai_client import OpenAISQLAnalyzer, get_openai_sql_analyzer
from app.models.schemas import AnalyzeQueryRequest, AnalyzeQueryResponse, ExecutionPlanAnalysis, QueryIssue
from app.rules import SQLRuleEngine, get_default_rule_engine
from app.services.execution_plan_analyzer import (
    ExecutionPlanAnalyzer,
    ExecutionPlanParseError,
    get_execution_plan_analyzer,
)


SEVERITY_PENALTIES = {
    "info": 0,
    "low": 3,
    "medium": 8,
    "high": 15,
    "critical": 25,
}
logger = logging.getLogger(__name__)
AI_ANALYSIS_TIMEOUT_SECONDS = 20.0
EMBEDDED_PLAN_TIMEOUT_SECONDS = 10.0

_FALLBACK_MESSAGES = {
    "en": {
        "ai_timeout": "OpenAI analysis exceeded {timeout:.1f} seconds and was skipped.",
        "ai_timeout_rec": "Retry for AI-generated recommendations, or use the deterministic SQL Server findings below.",
        "ai_timeout_summary": "Deterministic SQL Server analysis completed. AI analysis timed out and was skipped to keep the request responsive.",
        "no_key": "OpenAI analysis was skipped because OPENAI_API_KEY is not configured.",
        "no_key_rec": "Configure OPENAI_API_KEY to add AI-generated SQL Server optimization insights.",
        "no_key_summary": "Deterministic SQL Server rule analysis completed. Set OPENAI_API_KEY to add AI-generated optimization insights.",
        "rule_only_timeout": "Rule-engine SQL Server analysis completed. AI analysis was skipped because the request exceeded the response budget.",
        "rule_only_fail": "Rule-engine SQL Server analysis completed after the full analysis pipeline failed safely.",
        "rule_engine_fail": "Rule engine failed safely while analyzing the SQL text.",
        "rule_engine_fail_rec": "Inspect backend logs and retry after verifying the SQL payload.",
    },
    "tr": {
        "ai_timeout": "OpenAI analizi {timeout:.1f} saniyeyi aştı ve atlandı.",
        "ai_timeout_rec": "AI önerileri için yeniden deneyin veya aşağıdaki deterministik SQL Server bulgularını kullanın.",
        "ai_timeout_summary": "Deterministik SQL Server analizi tamamlandı. AI analizi zaman aşımına uğradı ve atlandı.",
        "no_key": "OPENAI_API_KEY yapılandırılmadığı için OpenAI analizi atlandı.",
        "no_key_rec": "AI destekli SQL Server optimizasyon önerileri için OPENAI_API_KEY ayarlayın.",
        "no_key_summary": "Deterministik SQL Server kural analizi tamamlandı. AI destekli öneriler için OPENAI_API_KEY ayarlayın.",
        "rule_only_timeout": "Kural motoru SQL Server analizi tamamlandı. İstek süresi aşıldığı için AI analizi atlandı.",
        "rule_only_fail": "Tam analiz hattı güvenli biçimde başarısız olduktan sonra kural motoru analizi tamamlandı.",
        "rule_engine_fail": "Kural motoru SQL metni analiz edilirken güvenli biçimde başarısız oldu.",
        "rule_engine_fail_rec": "Backend loglarını inceleyin ve SQL yükünü doğruladıktan sonra yeniden deneyin.",
    },
}


def _msg(lang: str, key: str, **kwargs) -> str:
    msgs = _FALLBACK_MESSAGES.get(lang, _FALLBACK_MESSAGES["en"])
    template = msgs.get(key, _FALLBACK_MESSAGES["en"][key])
    return template.format(**kwargs) if kwargs else template


class QueryAnalyzerService:
    def __init__(
        self,
        ai_analyzer: OpenAISQLAnalyzer,
        rule_engine: SQLRuleEngine,
        execution_plan_analyzer: ExecutionPlanAnalyzer,
    ) -> None:
        self.ai_analyzer = ai_analyzer
        self.rule_engine = rule_engine
        self.execution_plan_analyzer = execution_plan_analyzer

    async def analyze(self, request: AnalyzeQueryRequest) -> AnalyzeQueryResponse:
        lang = request.lang
        logger.info("query analysis pipeline started; lang=%s", lang)
        logger.info("rule engine started")
        rule_issues = self.rule_engine.analyze(request.sql, lang)
        logger.info("rule engine complete; issues=%s", len(rule_issues))
        execution_plan = await _analyze_execution_plan(request, self.execution_plan_analyzer)
        plan_issues = execution_plan.issues if execution_plan else []

        logger.info("AI analysis started")
        if self.ai_analyzer.is_configured:
            try:
                ai_response = await asyncio.wait_for(
                    self.ai_analyzer.analyze(
                        request,
                        rule_issues=[*rule_issues, *plan_issues],
                        execution_plan=execution_plan,
                    ),
                    timeout=AI_ANALYSIS_TIMEOUT_SECONDS,
                )
                logger.info("AI analysis complete; issues=%s", len(ai_response.issues))
            except TimeoutError:
                logger.warning("AI analysis timed out after %.1f seconds; returning deterministic fallback", AI_ANALYSIS_TIMEOUT_SECONDS)
                timeout_issue = QueryIssue(
                    issue_type="provider_error",
                    severity="info",
                    confidence_score=1.0,
                    message=_msg(lang, "ai_timeout", timeout=AI_ANALYSIS_TIMEOUT_SECONDS),
                    recommendation=_msg(lang, "ai_timeout_rec"),
                )
                issues = _dedupe_issues([*rule_issues, *plan_issues, timeout_issue])
                return _build_rule_only_response(
                    request=request,
                    issues=issues,
                    execution_plan=execution_plan,
                    summary=_msg(lang, "ai_timeout_summary"),
                )
            return _merge_analysis_results(request, rule_issues, plan_issues, ai_response, execution_plan)

        provider_issue = QueryIssue(
            issue_type="provider_error",
            severity="info",
            confidence_score=1.0,
            message=_msg(lang, "no_key"),
            recommendation=_msg(lang, "no_key_rec"),
        )
        issues = _dedupe_issues([*rule_issues, *plan_issues, provider_issue])
        logger.info("AI analysis complete; configured=false issues=%s", len(issues))
        return _build_rule_only_response(
            request=request,
            issues=issues,
            execution_plan=execution_plan,
            summary=_msg(lang, "no_key_summary"),
        )

    def analyze_rules_only(self, request: AnalyzeQueryRequest, summary: str) -> AnalyzeQueryResponse:
        lang = request.lang
        logger.info("rule engine started")
        try:
            issues = self.rule_engine.analyze(request.sql, lang)
            logger.info("rule engine complete; issues=%s", len(issues))
        except Exception:
            logger.exception("rule engine failed unexpectedly")
            issues = [
                QueryIssue(
                    issue_type="other",
                    severity="medium",
                    confidence_score=1.0,
                    message=_msg(lang, "rule_engine_fail"),
                    recommendation=_msg(lang, "rule_engine_fail_rec"),
                )
            ]
        return _build_rule_only_response(
            request=request,
            issues=issues,
            execution_plan=None,
            summary=summary,
        )


def _merge_analysis_results(
    request: AnalyzeQueryRequest,
    rule_issues: list[QueryIssue],
    plan_issues: list[QueryIssue],
    ai_response: AnalyzeQueryResponse,
    execution_plan: ExecutionPlanAnalysis | None,
) -> AnalyzeQueryResponse:
    merged_issues = _dedupe_issues([*rule_issues, *plan_issues, *ai_response.issues])
    ai_failed = any(issue.issue_type == "provider_error" for issue in ai_response.issues)
    score = _score_from_issues(merged_issues) if ai_failed else min(ai_response.performance_score, _score_from_issues(merged_issues))

    return AnalyzeQueryResponse(
        summary=ai_response.summary,
        performance_score=score,
        optimized_sql=ai_response.optimized_sql or request.sql,
        issues=merged_issues,
        estimated_impact=_estimate_rule_impact(merged_issues, request.lang) if ai_failed else ai_response.estimated_impact,
        estimated_gain_percent=ai_response.estimated_gain_percent,
        execution_plan=execution_plan or ai_response.execution_plan,
    )


def _build_rule_only_response(
    request: AnalyzeQueryRequest,
    issues: list[QueryIssue],
    execution_plan: ExecutionPlanAnalysis | None,
    summary: str,
) -> AnalyzeQueryResponse:
    return AnalyzeQueryResponse(
        summary=summary,
        performance_score=_score_from_issues(issues),
        optimized_sql=request.sql,
        issues=issues,
        estimated_impact=_estimate_rule_impact(issues, request.lang),
        estimated_gain_percent=None,
        execution_plan=execution_plan,
    )


async def _analyze_execution_plan(
    request: AnalyzeQueryRequest,
    execution_plan_analyzer: ExecutionPlanAnalyzer,
) -> ExecutionPlanAnalysis | None:
    if not request.execution_plan_xml:
        return None

    try:
        logger.info("query analysis embedded sqlplan parsing started")
        result = await asyncio.wait_for(
            asyncio.to_thread(execution_plan_analyzer.analyze_xml, request.execution_plan_xml),
            timeout=EMBEDDED_PLAN_TIMEOUT_SECONDS,
        )
        logger.info("query analysis embedded sqlplan parsing completed; issues=%s", len(result.issues))
        return result
    except TimeoutError:
        logger.warning("query analysis embedded sqlplan parsing timed out")
        msg = "Çalıştırma planı ayrıştırması zaman aşımına uğradı ve atlandı." if request.lang == "tr" else f"Execution plan parsing exceeded {EMBEDDED_PLAN_TIMEOUT_SECONDS:.1f} seconds and was skipped."
        rec = "Daha küçük bir .sqlplan dosyası yükleyin veya çalıştırma planı olmadan analiz edin." if request.lang == "tr" else "Upload a smaller .sqlplan file or analyze the query without the execution plan attachment."
        issue = QueryIssue(issue_type="execution_plan", severity="medium", confidence_score=1.0, message=msg, recommendation=rec)
        return ExecutionPlanAnalysis(summary=msg, plan_score=0, statement_count=0, estimated_subtree_cost=None, issues=[issue], metrics=[])
    except ExecutionPlanParseError as exc:
        logger.warning("query analysis embedded sqlplan parsing failed: %s", exc)
        msg = f"Çalıştırma planı XML ayrıştırılamadı: {exc}" if request.lang == "tr" else f"Execution plan XML could not be parsed: {exc}"
        rec = "SSMS veya Azure Data Studio'dan dışa aktarılmış geçerli bir SQL Server .sqlplan XML dosyası yükleyin." if request.lang == "tr" else "Upload a valid SQL Server .sqlplan XML file exported from SQL Server Management Studio or Azure Data Studio."
        issue = QueryIssue(issue_type="execution_plan", severity="medium", confidence_score=1.0, message=msg, recommendation=rec)
        return ExecutionPlanAnalysis(summary=msg, plan_score=0, statement_count=0, estimated_subtree_cost=None, issues=[issue], metrics=[])
    except Exception as exc:
        logger.exception("query analysis embedded sqlplan parsing failed unexpectedly")
        msg = f"Çalıştırma planı analizi güvenli biçimde başarısız oldu: {exc}" if request.lang == "tr" else f"Execution plan analysis failed safely: {exc}"
        rec = "Daha küçük veya yeni dışa aktarılmış bir .sqlplan dosyası deneyin." if request.lang == "tr" else "Try uploading a smaller or freshly exported SQL Server .sqlplan file."
        issue = QueryIssue(issue_type="execution_plan", severity="medium", confidence_score=0.7, message=msg, recommendation=rec)
        return ExecutionPlanAnalysis(summary=msg, plan_score=0, statement_count=0, estimated_subtree_cost=None, issues=[issue], metrics=[])


def _dedupe_issues(issues: list[QueryIssue]) -> list[QueryIssue]:
    deduped: dict[str, QueryIssue] = {}
    for issue in issues:
        key = _dedupe_key(issue)
        current = deduped.get(key)
        if current is None:
            deduped[key] = issue
            continue
        if _issue_weight(issue) > _issue_weight(current):
            deduped[key] = issue
    return list(deduped.values())


def _dedupe_key(issue: QueryIssue) -> str:
    text = f"{issue.issue_type} {issue.message}".lower()
    if issue.issue_type == "non_sargable_predicate":
        if "like" in text and ("wildcard" in text or "%" in text or "baş" in text):
            return "like_leading_wildcard"
        if "year" in text or "year()" in text:
            return "year_function_in_where"
        if "function" in text or "scalar" in text or "skalar" in text or "fonksiyon" in text:
            return "scalar_function_predicate"
    if issue.issue_type == "function_on_indexed_column" and ("predicate" in text or "where" in text or "koşul" in text):
        return "scalar_function_predicate"
    if issue.issue_type == "unnecessary_join" and "cross" in text:
        return "cross_join"
    return issue.issue_type


def _issue_weight(issue: QueryIssue) -> float:
    return SEVERITY_PENALTIES.get(issue.severity, 0) + issue.confidence_score


def _score_from_issues(issues: list[QueryIssue]) -> int:
    penalty = sum(SEVERITY_PENALTIES.get(issue.severity, 8) for issue in issues if issue.issue_type != "provider_error")
    return max(0, min(100, 100 - penalty))


def _estimate_rule_impact(issues: list[QueryIssue], lang: str = "en") -> str:
    actionable = [issue for issue in issues if issue.issue_type != "provider_error"]
    if not actionable:
        return "Deterministik SQL Server kural sorunu tespit edilmedi." if lang == "tr" else "No deterministic SQL Server rule issues were detected."

    high_count = sum(1 for issue in actionable if issue.severity in {"high", "critical"})
    if high_count:
        return (
            "Potansiyel olarak yüksek etki; deterministik kurallar SQL Server'da tarama, aşırı okuma veya kötü ölçeklenebilirliğe yol açan desenler tespit etti."
            if lang == "tr"
            else "Potentially high impact; deterministic rules found patterns that often cause scans, excessive reads, or poor scalability in SQL Server."
        )
    return (
        "Potansiyel olarak orta düzeyde etki; deterministik kurallar üretim öncesinde incelemeye değer sorgu desenleri tespit etti."
        if lang == "tr"
        else "Potentially moderate impact; deterministic rules found query patterns worth reviewing before production use."
    )


@lru_cache(maxsize=1)
def get_query_analyzer_service() -> QueryAnalyzerService:
    return QueryAnalyzerService(
        ai_analyzer=get_openai_sql_analyzer(),
        rule_engine=get_default_rule_engine(),
        execution_plan_analyzer=get_execution_plan_analyzer(),
    )
