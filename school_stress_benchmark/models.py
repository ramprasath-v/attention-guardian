"""Immutable data model for the school-only stress benchmark."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Decision(str, Enum):
    ATTENTION = "ATTENTION"
    IGNORE = "IGNORE"


class EventKind(str, Enum):
    SCHOOL_COMMUNICATION = "school_communication"
    PARENT_ACTION = "parent_action"


class StressPattern(str, Enum):
    SIMULTANEOUS_OBLIGATIONS = "simultaneous_obligations"
    SIMILAR_FORMS_TWO_CHILDREN = "similar_forms_two_children"
    MULTI_PART_REQUIREMENT = "multi_part_requirement"
    SCHEDULE_CORRECTION = "schedule_correction"
    COMPLETED_THEN_REACTIVATED = "completed_then_reactivated"
    INTERLEAVED_LONG_RUNNING = "interleaved_long_running"


@dataclass(frozen=True)
class Event:
    id: str
    timestamp: str
    kind: EventKind
    thread: str
    text: str
    decision: Decision | None = None
    rationale: str | None = None


@dataclass(frozen=True)
class BenchmarkCase:
    id: str
    title: str
    description: str
    stress_pattern: StressPattern
    events: tuple[Event, ...]

    @property
    def decision_events(self) -> tuple[Event, ...]:
        """School communications that receive benchmark decisions."""

        return tuple(
            event
            for event in self.events
            if event.kind is EventKind.SCHOOL_COMMUNICATION
        )

    @property
    def context_events(self) -> tuple[Event, ...]:
        """Parent actions retained as state evidence but not classified."""

        return tuple(
            event for event in self.events if event.kind is EventKind.PARENT_ACTION
        )
