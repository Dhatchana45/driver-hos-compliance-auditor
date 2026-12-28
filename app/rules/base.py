
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


RuleStatus = Literal[
    "COMPLIANT",
    "VIOLATION",
    "INDETERMINATE",
]


@dataclass
class RuleViolation:
    rule_code: str
    title: str
    occurred_at: datetime
    limit_seconds: int
    observed_seconds: int
    description: str


@dataclass
class RuleEvaluation:
    rule_code: str
    status: RuleStatus
    violations: list[RuleViolation] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
