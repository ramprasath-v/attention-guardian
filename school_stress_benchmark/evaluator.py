"""Deterministic evaluator for frozen school-stress predictions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from .cases import CASES
from .models import BenchmarkCase, Decision


@dataclass(frozen=True)
class EvaluationRow:
    event_id: str
    expected: Decision
    predicted: Decision
    correct: bool
    ground_truth_rationale: str


@dataclass(frozen=True)
class EvaluationReport:
    total: int
    correct: int
    attention_total: int
    ignore_total: int
    false_negatives: int
    false_positives: int
    rows: tuple[EvaluationRow, ...]

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    @property
    def attention_recall(self) -> float:
        if not self.attention_total:
            return 0.0
        return (self.attention_total - self.false_negatives) / self.attention_total


def evaluate(
    predictions: Mapping[str, Decision | str],
    cases: Sequence[BenchmarkCase] = CASES,
) -> EvaluationReport:
    """Compare exactly one prediction per decision event with frozen truth."""

    expected_events = tuple(event for case in cases for event in case.decision_events)
    expected_ids = {event.id for event in expected_events}
    supplied_ids = set(predictions)
    missing = sorted(expected_ids - supplied_ids)
    unknown = sorted(supplied_ids - expected_ids)
    if missing or unknown:
        parts = []
        if missing:
            parts.append(f"missing event IDs: {', '.join(missing)}")
        if unknown:
            parts.append(f"unknown event IDs: {', '.join(unknown)}")
        raise ValueError("; ".join(parts))

    rows = []
    for event in expected_events:
        try:
            predicted = Decision(predictions[event.id])
        except ValueError as error:
            raise ValueError(
                f"invalid decision for {event.id}: {predictions[event.id]!r}"
            ) from error
        assert event.decision is not None
        assert event.rationale is not None
        rows.append(
            EvaluationRow(
                event.id,
                event.decision,
                predicted,
                predicted is event.decision,
                event.rationale,
            )
        )

    frozen_rows = tuple(rows)
    attention_total = sum(
        row.expected is Decision.ATTENTION for row in frozen_rows
    )
    ignore_total = sum(row.expected is Decision.IGNORE for row in frozen_rows)
    false_negatives = sum(
        row.expected is Decision.ATTENTION and row.predicted is Decision.IGNORE
        for row in frozen_rows
    )
    false_positives = sum(
        row.expected is Decision.IGNORE and row.predicted is Decision.ATTENTION
        for row in frozen_rows
    )
    return EvaluationReport(
        total=len(frozen_rows),
        correct=sum(row.correct for row in frozen_rows),
        attention_total=attention_total,
        ignore_total=ignore_total,
        false_negatives=false_negatives,
        false_positives=false_positives,
        rows=frozen_rows,
    )
