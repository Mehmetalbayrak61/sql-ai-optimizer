from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
import logging
import time

from app.models.schemas import ExecutionPlanAnalysis, ExecutionPlanMetric, QueryIssue


MAX_SQLPLAN_BYTES = 5 * 1024 * 1024
MAX_TARGET_NODES = 50_000
PARSER_TIMEOUT_SECONDS = 10
SEVERITY_PENALTIES = {
    "info": 0,
    "low": 3,
    "medium": 8,
    "high": 15,
    "critical": 25,
}

logger = logging.getLogger(__name__)


class ExecutionPlanParseError(ValueError):
    pass


@dataclass(frozen=True)
class PlanOperator:
    physical_op: str


@dataclass(frozen=True)
class TargetedPlanNodes:
    table_scans: list[ET.Element]
    index_scans: list[ET.Element]
    key_lookups: list[ET.Element]
    parallelism: list[ET.Element]
    statements: list[ET.Element]
    missing_indexes: list[ET.Element]
    missing_index_groups: list[ET.Element]
    warnings: list[ET.Element]
    spill_nodes: list[ET.Element]


class ExecutionPlanAnalyzer:
    def analyze_xml(self, plan_xml: str | bytes, lightweight: bool = True) -> ExecutionPlanAnalysis:
        started_at = time.monotonic()
        logger.info("sqlplan parser started; lightweight=%s", lightweight)

        try:
            stage_started = time.monotonic()
            root = _parse_plan_xml(plan_xml)
            _log_stage("parse_xml", stage_started)
            _raise_if_timed_out(started_at, "parse XML")

            logger.info("sqlplan XML parsed; root=%s", _local_name(root.tag))

            stage_started = time.monotonic()
            nodes = _extract_targeted_nodes(root)
            _log_stage(
                "targeted_xpath",
                stage_started,
                extra=(
                    f"table_scans={len(nodes.table_scans)} index_scans={len(nodes.index_scans)} "
                    f"key_lookups={len(nodes.key_lookups)} parallelism={len(nodes.parallelism)} "
                    f"statements={len(nodes.statements)} missing_indexes={len(nodes.missing_indexes)} "
                    f"warnings={len(nodes.warnings)} spills={len(nodes.spill_nodes)}"
                ),
            )
            _raise_if_timed_out(started_at, "targeted XPath extraction")

            stage_started = time.monotonic()
            operators = _operators_from_targeted_nodes(nodes)
            _log_stage("operator_extraction", stage_started, extra=f"operators={len(operators)}")
            logger.info("sqlplan supported operators extracted; count=%s", len(operators))
            _raise_if_timed_out(started_at, "operator extraction")

            stage_started = time.monotonic()
            statement_count = len(nodes.statements)
            estimated_cost = _total_estimated_subtree_cost(nodes)
            issues = _dedupe_issues(_detect_issues(nodes, operators))
            _log_stage("issue_detection", stage_started, extra=f"issues={len(issues)}")
        except ExecutionPlanParseError as exc:
            logger.warning("sqlplan parser returned fallback; error=%s", exc)
            return _fallback_analysis(f"Execution plan could not be fully parsed: {exc}")
        except Exception as exc:
            logger.exception("sqlplan parser failed unexpectedly")
            return _fallback_analysis(f"Execution plan parsing failed unexpectedly: {exc}")

        result = ExecutionPlanAnalysis(
            summary=_build_summary(issues, operators),
            plan_score=_score_from_issues(issues),
            statement_count=statement_count,
            estimated_subtree_cost=estimated_cost,
            issues=issues,
            metrics=_build_metrics(issues, operators, statement_count, estimated_cost),
        )
        logger.info("sqlplan parser completed; elapsed_ms=%.2f", _elapsed_ms(started_at))
        return result


def get_execution_plan_analyzer() -> ExecutionPlanAnalyzer:
    return ExecutionPlanAnalyzer()


def _parse_plan_xml(plan_xml: str | bytes) -> ET.Element:
    logger.info("sqlplan stage=parse_xml")
    raw = plan_xml.encode("utf-8") if isinstance(plan_xml, str) else plan_xml
    if len(raw) > MAX_SQLPLAN_BYTES:
        raise ExecutionPlanParseError("Execution plan is too large. Maximum supported size is 5 MB.")
    if b"<!DOCTYPE" in raw[:2048].upper():
        raise ExecutionPlanParseError("Execution plans with DOCTYPE declarations are not supported.")

    try:
        return ET.fromstring(raw)
    except ET.ParseError as exc:
        raise ExecutionPlanParseError(f"Invalid SQL Server execution plan XML: {exc}") from exc


def _operators_from_targeted_nodes(nodes: TargetedPlanNodes) -> list[PlanOperator]:
    return [
        *(PlanOperator("Table Scan") for _ in nodes.table_scans),
        *(PlanOperator("Index Scan") for _ in nodes.index_scans),
        *(PlanOperator("Key Lookup") for _ in nodes.key_lookups),
        *(PlanOperator("Parallelism") for _ in nodes.parallelism),
    ]


def _detect_issues(nodes: TargetedPlanNodes, operators: list[PlanOperator]) -> list[QueryIssue]:
    logger.info("sqlplan stage=detect_issues")
    issues: list[QueryIssue] = []
    issues.extend(_detect_scans(operators))
    issues.extend(_detect_key_lookups(operators))
    issues.extend(_detect_missing_indexes(nodes))
    issues.extend(_detect_warnings(nodes))
    issues.extend(_detect_parallelism(nodes, operators))
    issues.extend(_detect_tempdb_spills(nodes))
    return issues


def _detect_scans(operators: list[PlanOperator]) -> list[QueryIssue]:
    table_scans = [operator for operator in operators if operator.physical_op == "Table Scan"]
    index_scans = [operator for operator in operators if operator.physical_op in {"Index Scan", "Clustered Index Scan"}]
    issues: list[QueryIssue] = []

    if table_scans:
        issues.append(
            QueryIssue(
                issue_type="table_scan",
                severity="high",
                confidence_score=0.93,
                message=f"{len(table_scans)} table scan operator(s) detected in the execution plan.",
                recommendation="Review predicates and indexing. Table scans on large tables often indicate missing indexes or non-sargable filters.",
            )
        )

    if index_scans:
        severity = "high" if len(index_scans) >= 3 else "medium"
        issues.append(
            QueryIssue(
                issue_type="index_scan",
                severity=severity,
                confidence_score=0.88,
                message=f"{len(index_scans)} index scan operator(s) detected.",
                recommendation="Check whether predicates can seek into an index. Consider better key order, filtered indexes, or predicate rewrites.",
            )
        )

    return issues


def _detect_key_lookups(operators: list[PlanOperator]) -> list[QueryIssue]:
    key_lookups = [operator for operator in operators if "Key Lookup" in operator.physical_op or "RID Lookup" in operator.physical_op]
    if not key_lookups:
        return []

    return [
        QueryIssue(
            issue_type="key_lookup",
            severity="high" if len(key_lookups) > 1 else "medium",
            confidence_score=0.91,
            message=f"{len(key_lookups)} lookup operator(s) detected.",
            recommendation="Consider covering indexes with INCLUDE columns when lookups occur repeatedly for many rows.",
        )
    ]


def _detect_missing_indexes(nodes: TargetedPlanNodes) -> list[QueryIssue]:
    missing_indexes = nodes.missing_indexes
    if not missing_indexes:
        return []

    groups = nodes.missing_index_groups
    best_impact = max((_float_attr(group, "Impact") for group in groups), default=0.0)
    severity = "critical" if best_impact >= 75 else "high"

    return [
        QueryIssue(
            issue_type="missing_index",
            severity=severity,
            confidence_score=0.95,
            message=f"{len(missing_indexes)} missing index recommendation(s) found in the execution plan. Highest optimizer impact: {best_impact:.1f}%.",
            recommendation="Validate the missing index recommendations against workload, existing indexes, write overhead, and column selectivity before creating indexes.",
        )
    ]


def _detect_warnings(nodes: TargetedPlanNodes) -> list[QueryIssue]:
    warning_count = len(nodes.warnings)
    sort_spills = [node for node in nodes.spill_nodes if _local_name(node.tag) == "SortSpillDetails"]
    if not warning_count and not sort_spills:
        return []

    severity = "high" if sort_spills else "medium"
    return [
        QueryIssue(
            issue_type="sort_warning",
            severity=severity,
            confidence_score=0.84 if sort_spills else 0.65,
            message=f"{warning_count} execution plan warning node(s) detected" + (f", including {len(sort_spills)} sort spill detail node(s)." if sort_spills else "."),
            recommendation="Review SQL Server plan warnings for spills, excessive memory grants, conversion warnings, and sort/hash pressure.",
        )
    ]


def _detect_parallelism(nodes: TargetedPlanNodes, operators: list[PlanOperator]) -> list[QueryIssue]:
    parallel_ops = [operator for operator in operators if operator.physical_op == "Parallelism"]
    exchange_spills = [node for node in nodes.spill_nodes if _local_name(node.tag) == "ExchangeSpillDetails"]
    if not parallel_ops and not exchange_spills:
        return []

    severity = "high" if exchange_spills else "low"
    return [
        QueryIssue(
            issue_type="parallelism_issue",
            severity=severity,
            confidence_score=0.72 if not exchange_spills else 0.9,
            message=f"{len(parallel_ops)} parallelism operator(s) detected" + (f" with {len(exchange_spills)} exchange spill warning(s)." if exchange_spills else "."),
            recommendation="Review cost threshold for parallelism, MAXDOP, skewed exchanges, and whether indexes can reduce the need for parallel scans.",
        )
    ]


def _detect_tempdb_spills(nodes: TargetedPlanNodes) -> list[QueryIssue]:
    spill_tags = {
        "HashSpillDetails",
        "SortSpillDetails",
        "ExchangeSpillDetails",
        "SpillToTempDb",
    }
    spills = [node for node in nodes.spill_nodes if _local_name(node.tag) in spill_tags]
    if not spills:
        return []

    return [
        QueryIssue(
            issue_type="tempdb_spill",
            severity="critical" if len(spills) > 1 else "high",
            confidence_score=0.93,
            message=f"{len(spills)} tempdb spill warning(s) detected in the plan.",
            recommendation="Inspect memory grants, cardinality estimates, statistics, row width, and sort/hash operators spilling to tempdb.",
        )
    ]


def _build_summary(issues: list[QueryIssue], operators: list[PlanOperator]) -> str:
    if not issues:
        return f"Execution plan parsed successfully with {len(operators)} operator(s) and no major deterministic plan warnings."

    high_risk = [issue for issue in issues if issue.severity in {"high", "critical"}]
    return f"Execution plan parsed successfully with {len(operators)} operator(s). Found {len(issues)} plan issue(s), including {len(high_risk)} high-risk SQL Server performance concern(s)."


def _build_metrics(
    issues: list[QueryIssue],
    operators: list[PlanOperator],
    statement_count: int,
    estimated_cost: float | None,
) -> list[ExecutionPlanMetric]:
    counts = Counter(operator.physical_op for operator in operators if operator.physical_op)
    return [
        ExecutionPlanMetric(label="Statements", value=statement_count, severity="info"),
        ExecutionPlanMetric(label="Supported Operators", value=len(operators), severity="info"),
        ExecutionPlanMetric(label="Estimated Cost", value=round(estimated_cost or 0.0, 2), severity="info"),
        ExecutionPlanMetric(label="Scans", value=counts["Table Scan"] + counts["Index Scan"], severity="high" if any(issue.issue_type in {"table_scan", "index_scan"} for issue in issues) else "info"),
        ExecutionPlanMetric(label="Lookups", value=counts["Key Lookup"] + counts["RID Lookup"], severity="high" if any(issue.issue_type == "key_lookup" for issue in issues) else "info"),
        ExecutionPlanMetric(label="Spills", value=sum(1 for issue in issues if issue.issue_type == "tempdb_spill"), severity="critical" if any(issue.issue_type == "tempdb_spill" for issue in issues) else "info"),
    ]


def _score_from_issues(issues: list[QueryIssue]) -> int:
    penalty = sum(SEVERITY_PENALTIES.get(issue.severity, 8) for issue in issues)
    return max(0, min(100, 100 - penalty))


def _dedupe_issues(issues: list[QueryIssue]) -> list[QueryIssue]:
    deduped: dict[str, QueryIssue] = {}
    for issue in issues:
        current = deduped.get(issue.issue_type)
        if current is None or issue.confidence_score > current.confidence_score:
            deduped[issue.issue_type] = issue
    return list(deduped.values())


def _total_estimated_subtree_cost(nodes: TargetedPlanNodes) -> float | None:
    costs = [_float_attr(statement, "StatementSubTreeCost") for statement in nodes.statements]
    if not costs:
        costs = [
            *(_float_attr(relop, "EstimatedTotalSubtreeCost") for relop in nodes.table_scans),
            *(_float_attr(relop, "EstimatedTotalSubtreeCost") for relop in nodes.index_scans),
            *(_float_attr(relop, "EstimatedTotalSubtreeCost") for relop in nodes.key_lookups),
            *(_float_attr(relop, "EstimatedTotalSubtreeCost") for relop in nodes.parallelism),
        ]
    return round(sum(costs), 4) if costs else None


def _float_attr(node: ET.Element, name: str) -> float:
    try:
        return float(node.attrib.get(name, "0") or 0)
    except ValueError:
        return 0.0


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _extract_targeted_nodes(root: ET.Element) -> TargetedPlanNodes:
    table_scans = _find_relops(root, "Table Scan")
    index_scans = [*_find_relops(root, "Index Scan"), *_find_relops(root, "Clustered Index Scan")]
    key_lookups = [*_find_relops(root, "Key Lookup"), *_find_relops(root, "RID Lookup")]
    parallelism = _find_relops(root, "Parallelism")
    statements = _findall(root, "StmtSimple", root)
    missing_indexes = _findall(root, "MissingIndex", root)
    missing_index_groups = _findall(root, "MissingIndexGroup", root)
    warnings = _findall(root, "Warnings", root)
    spill_nodes = [
        *_findall(root, "SpillToTempDb", root),
        *_findall(root, "HashSpillDetails", root),
        *_findall(root, "SortSpillDetails", root),
        *_findall(root, "ExchangeSpillDetails", root),
    ]

    target_count = (
        len(table_scans)
        + len(index_scans)
        + len(key_lookups)
        + len(parallelism)
        + len(statements)
        + len(missing_indexes)
        + len(missing_index_groups)
        + len(warnings)
        + len(spill_nodes)
    )
    if target_count > MAX_TARGET_NODES:
        raise ExecutionPlanParseError(f"Execution plan has too many target nodes ({target_count}); maximum supported is {MAX_TARGET_NODES}.")

    return TargetedPlanNodes(
        table_scans=table_scans,
        index_scans=index_scans,
        key_lookups=key_lookups,
        parallelism=parallelism,
        statements=statements,
        missing_indexes=missing_indexes,
        missing_index_groups=missing_index_groups,
        warnings=warnings,
        spill_nodes=spill_nodes,
    )


def _find_relops(root: ET.Element, physical_op: str) -> list[ET.Element]:
    namespace = _showplan_namespace(root)
    if namespace:
        return root.findall(f".//sp:RelOp[@PhysicalOp='{physical_op}']", {"sp": namespace})
    return root.findall(f".//RelOp[@PhysicalOp='{physical_op}']")


def _findall(node: ET.Element, local_name: str, root: ET.Element) -> list[ET.Element]:
    namespace = _showplan_namespace(root)
    if namespace:
        return node.findall(f".//sp:{local_name}", {"sp": namespace})
    return node.findall(f".//{local_name}")

def _showplan_namespace(root: ET.Element) -> str | None:
    if root.tag.startswith("{") and "}" in root.tag:
        return root.tag[1:].split("}", 1)[0]
    return None


def _raise_if_timed_out(started_at: float, stage: str) -> None:
    elapsed = time.monotonic() - started_at
    if elapsed > PARSER_TIMEOUT_SECONDS:
        raise ExecutionPlanParseError(f"Execution plan parsing exceeded {PARSER_TIMEOUT_SECONDS} seconds during {stage}.")


def _log_stage(stage: str, started_at: float, extra: str | None = None) -> None:
    suffix = f" {extra}" if extra else ""
    logger.info("sqlplan stage=%s elapsed_ms=%.2f%s", stage, _elapsed_ms(started_at), suffix)


def _elapsed_ms(started_at: float) -> float:
    return (time.monotonic() - started_at) * 1000


def _fallback_analysis(message: str) -> ExecutionPlanAnalysis:
    issue = QueryIssue(
        issue_type="execution_plan",
        severity="medium",
        confidence_score=0.6,
        message=message,
        recommendation="Try uploading a smaller SQL Server .sqlplan file exported from SSMS or Azure Data Studio.",
    )
    return ExecutionPlanAnalysis(
        summary=message,
        plan_score=0,
        statement_count=0,
        estimated_subtree_cost=None,
        issues=[issue],
        metrics=[],
    )
