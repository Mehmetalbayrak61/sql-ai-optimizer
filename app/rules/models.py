from collections.abc import Callable
from dataclasses import dataclass

from app.models.schemas import QueryIssue


RuleDetector = Callable[[str, str], list[QueryIssue]]


@dataclass(frozen=True)
class SQLRule:
    rule_id: str
    description: str
    detector: RuleDetector
