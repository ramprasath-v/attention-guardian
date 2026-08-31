"""Public API for the Attention Guardian benchmark."""

from .cases import CASES
from .evaluator import EvaluationReport, EvaluationRow, evaluate
from .models import BenchmarkCase, Decision, Event, EventKind

__all__ = [
    "CASES",
    "BenchmarkCase",
    "Decision",
    "EvaluationReport",
    "EvaluationRow",
    "Event",
    "EventKind",
    "evaluate",
]
