import re

from app.models.schemas import QueryIssue
from app.rules.detectors import (
    detect_cross_join,
    detect_cursor,
    detect_distinct_misuse,
    detect_like_leading_wildcard,
    detect_nolock,
    detect_order_by_without_top,
    detect_scalar_function_predicate,
    detect_select_star,
    detect_year_in_where,
)
from app.rules.models import SQLRule


class SQLRuleEngine:
    def __init__(self, rules: list[SQLRule]) -> None:
        self.rules = rules

    def analyze(self, sql: str, lang: str = "en") -> list[QueryIssue]:
        sql = _strip_comments(sql)
        issues: list[QueryIssue] = []
        for rule in self.rules:
            issues.extend(rule.detector(sql, lang))
        return _dedupe_issues(issues)


def get_default_rules() -> list[SQLRule]:
    return [
        SQLRule("select_star", "Detect SELECT * projections.", detect_select_star),
        SQLRule("year_function_in_where", "Detect YEAR() inside WHERE predicates.", detect_year_in_where),
        SQLRule("nolock_hint", "Detect NOLOCK table hints.", detect_nolock),
        SQLRule("cursor_usage", "Detect cursor-based T-SQL.", detect_cursor),
        SQLRule("cross_join", "Detect CROSS JOIN Cartesian products.", detect_cross_join),
        SQLRule("like_leading_wildcard", "Detect LIKE patterns with a leading wildcard.", detect_like_leading_wildcard),
        SQLRule("distinct_misuse", "Detect DISTINCT that may mask duplicate joins.", detect_distinct_misuse),
        SQLRule("order_by_without_top", "Detect ORDER BY without TOP/OFFSET/FETCH.", detect_order_by_without_top),
        SQLRule("scalar_function_predicate", "Detect scalar functions used in predicates.", detect_scalar_function_predicate),
    ]


def get_default_rule_engine() -> SQLRuleEngine:
    return SQLRuleEngine(rules=get_default_rules())


def _dedupe_issues(issues: list[QueryIssue]) -> list[QueryIssue]:
    deduped: dict[str, QueryIssue] = {}
    for issue in issues:
        current = deduped.get(issue.issue_type)
        if current is None or issue.confidence_score > current.confidence_score:
            deduped[issue.issue_type] = issue
    return list(deduped.values())


def _strip_comments(sql: str) -> str:
    without_block_comments = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"--.*?$", " ", without_block_comments, flags=re.MULTILINE)
