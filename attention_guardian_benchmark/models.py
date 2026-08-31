"""Data model for deterministic, stateful school-communication cases."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Decision(str, Enum):
    ATTENTION = "ATTENTION"
    IGNORE = "IGNORE"


class EventKind(str, Enum):
    SCHOOL_COMMUNICATION = "school_communication"
    PARENT_ACTION = "parent_action"


@dataclass(frozen=True)
class Event:
    id: str
    timestamp: str
    kind: EventKind
    thread: str
    text: str
    decision: Decision | None = None
    reason: str | None = None


@dataclass(frozen=True)
class BenchmarkCase:
    id: str
    name: str
    description: str
    events: tuple[Event, ...]

    @property
    def school_communications(self) -> tuple[Event, ...]:
        return tuple(
            event
            for event in self.events
            if event.kind is EventKind.SCHOOL_COMMUNICATION
        )
