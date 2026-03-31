"""Dataclasses and small helpers for evaluation results."""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FieldResult:
    path: str
    doc_id: str
    doc_type: str
    kind: str
    match: bool
    expected: Any
    actual: Any
    detail: str = ""


@dataclass
class EvaluationAggregates:
    by_kind: dict[str, list[bool]] = field(default_factory=lambda: defaultdict(list))
    by_path: dict[str, list[bool]] = field(default_factory=lambda: defaultdict(list))
    by_doc_type: dict[str, list[bool]] = field(default_factory=lambda: defaultdict(list))
    failures: list[FieldResult] = field(default_factory=list)


def accuracy_ratio(values: list[bool]) -> float:
    if not values:
        return 1.0
    return sum(values) / len(values)
