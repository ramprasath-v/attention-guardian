"""One-shot existing Iteration 1 Guardian on the frozen school stress benchmark."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field

from school_stress_benchmark import CASES, Decision, Event, EventKind


MODEL = "gemini-2.5-pro"
TEMPERATURE = 0
OUTPUT_PATH = Path("results/school_stress_guardian_results.json")


class Obligation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    status: Literal["unresolved", "completed", "superseded", "canceled"]
    deadline: str | None
    requires_parent_action: bool
    source_event: str
    reason: str


class ImportantChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str
    acknowledged: bool
    source_event: str


class ThreadState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thread_id: str
    topic: str
    current_obligations: list[Obligation] = Field(default_factory=list)
    important_changes: list[ImportantChange] = Field(default_factory=list)


class StructuredState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    threads: list[ThreadState] = Field(default_factory=list)


class ParentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    updated_state: StructuredState


class SchoolDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: Literal["ATTENTION", "IGNORE"]
    reason: str
    updated_state: StructuredState


@dataclass(frozen=True)
class GuardianDecision:
    case_id: str
    case_title: str
    event: Event
    preceding_history: tuple[Event, ...]
    preceding_state: StructuredState
    resulting_state: StructuredState
    model_label: Decision | None
    model_reason: str
    raw_response: str

    @property
    def correct(self) -> bool:
        return self.model_label is self.event.decision


def gcloud_project() -> str | None:
    result = subprocess.run(
        ["gcloud", "config", "get", "project"],
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def event_payload(event: Event) -> str:
    return json.dumps(
        {
            "event_id": event.id,
            "timestamp": event.timestamp,
            "event_type": event.kind.value,
            "thread_id": event.thread,
            "text": event.text,
        },
        indent=2,
    )


def event_dict(event: Event) -> dict[str, str]:
    return {
        "event_id": event.id,
        "timestamp": event.timestamp,
        "event_type": event.kind.value,
        "thread_id": event.thread,
        "text": event.text,
    }


def common_prompt(state: StructuredState, event: Event) -> str:
    # This is the existing Iteration 1 structured-context prompt.
    return f"""Maintain a small structured record of school-related threads.
Update the state using only the current state, the new event, and this conversation's prior event history. Preserve relevant unaffected state. Do not invent facts.

Current structured state:
{state.model_dump_json(indent=2)}

New event:
{event_payload(event)}
"""


def run_case(client: genai.Client, case) -> list[GuardianDecision]:
    # A new chat and empty state enforce complete isolation between scenarios.
    chat = client.chats.create(model=MODEL)
    state = StructuredState()
    preceding_history: list[Event] = []
    decisions: list[GuardianDecision] = []

    for event in case.events:
        if event.kind is EventKind.PARENT_ACTION:
            prompt = common_prompt(state, event) + """

Update the structured state to reflect this parent action or acknowledgment.
Do not classify it as ATTENTION or IGNORE. Return only the updated state in the required JSON shape."""
            response = chat.send_message(
                prompt,
                config=types.GenerateContentConfig(
                    temperature=TEMPERATURE,
                    response_mime_type="application/json",
                    response_schema=ParentUpdate,
                ),
            )
            update = ParentUpdate.model_validate_json(response.text or "")
            state = update.updated_state
        else:
            preceding_state = state.model_copy(deep=True)
            prompt = common_prompt(state, event) + """

First update the structured state for this school communication. Then decide whether the new communication requires the parent's attention right now based on whether it creates, changes, reactivates, cancels, supersedes, or merely repeats a parent obligation.

Use this decision definition:
ATTENTION if the newest communication contains:
1. an unresolved parent obligation/action, OR
2. a material new change the parent should know about.
IGNORE otherwise.

Return ATTENTION or IGNORE, one short reason, and the updated structured state in the required JSON shape."""
            response = chat.send_message(
                prompt,
                config=types.GenerateContentConfig(
                    temperature=TEMPERATURE,
                    response_mime_type="application/json",
                    response_schema=SchoolDecision,
                ),
            )
            raw_response = response.text or ""
            try:
                result = SchoolDecision.model_validate_json(raw_response)
            except ValueError:
                decisions.append(
                    GuardianDecision(
                        case.id,
                        case.title,
                        event,
                        tuple(preceding_history),
                        preceding_state,
                        state.model_copy(deep=True),
                        None,
                        raw_response.strip() or "(empty response)",
                        raw_response,
                    )
                )
            else:
                state = result.updated_state
                decisions.append(
                    GuardianDecision(
                        case.id,
                        case.title,
                        event,
                        tuple(preceding_history),
                        preceding_state,
                        state.model_copy(deep=True),
                        Decision(result.label),
                        result.reason,
                        raw_response,
                    )
                )
        preceding_history.append(event)

    return decisions


def metrics(decisions: list[GuardianDecision]) -> dict[str, object]:
    total = len(decisions)
    correct = sum(item.correct for item in decisions)
    attention_total = sum(
        item.event.decision is Decision.ATTENTION for item in decisions
    )
    ignore_total = sum(item.event.decision is Decision.IGNORE for item in decisions)
    attention_correct = sum(
        item.event.decision is Decision.ATTENTION
        and item.model_label is Decision.ATTENTION
        for item in decisions
    )
    ignore_correct = sum(
        item.event.decision is Decision.IGNORE
        and item.model_label is Decision.IGNORE
        for item in decisions
    )
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total,
        "attention_total": attention_total,
        "attention_recall": attention_correct / attention_total,
        "ignore_total": ignore_total,
        "ignore_recall": ignore_correct / ignore_total,
        "false_negatives": sum(
            item.event.decision is Decision.ATTENTION
            and item.model_label is not Decision.ATTENTION
            for item in decisions
        ),
        "false_positives": sum(
            item.event.decision is Decision.IGNORE
            and item.model_label is Decision.ATTENTION
            for item in decisions
        ),
        "unparseable_responses": sum(
            item.model_label is None for item in decisions
        ),
    }


def result_document(
    project: str, location: str, decisions: list[GuardianDecision]
) -> dict[str, object]:
    by_scenario = []
    for case in CASES:
        items = [item for item in decisions if item.case_id == case.id]
        correct = sum(item.correct for item in items)
        by_scenario.append(
            {
                "scenario_id": case.id,
                "scenario_title": case.title,
                "correct": correct,
                "total": len(items),
                "accuracy": correct / len(items),
            }
        )

    audit = []
    for item in decisions:
        audit.append(
            {
                "scenario_id": item.case_id,
                "scenario_title": item.case_title,
                "event_id": item.event.id,
                "communication_text": item.event.text,
                "expected_decision": item.event.decision.value,
                "actual_decision": (
                    item.model_label.value if item.model_label else "UNPARSEABLE"
                ),
                "correct": item.correct,
                "reason": item.model_reason,
                "preceding_history": [
                    event_dict(event) for event in item.preceding_history
                ],
                "preceding_state": item.preceding_state.model_dump(mode="json"),
                "resulting_state": item.resulting_state.model_dump(mode="json"),
                "raw_model_response": item.raw_response,
            }
        )

    return {
        "system": "Attention Guardian existing Iteration 1 structured context",
        "model": MODEL,
        "temperature": TEMPERATURE,
        "vertex_project": project,
        "vertex_location": location,
        "retries": 0,
        "verification_passes": 0,
        "benchmark_counts": {
            "scenarios": 6,
            "events": 72,
            "classified_decisions": 51,
            "attention": 23,
            "ignore": 28,
            "context_only": 21,
        },
        "metrics": metrics(decisions),
        "accuracy_by_scenario": by_scenario,
        "audit": audit,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=os.getenv("GOOGLE_CLOUD_PROJECT"),
        help="Vertex project (defaults to explicitly set GOOGLE_CLOUD_PROJECT)",
    )
    parser.add_argument(
        "--location", default=os.getenv("GOOGLE_CLOUD_LOCATION", "global")
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help=f"result JSON path (default: {OUTPUT_PATH}; existing files are never overwritten)",
    )
    args = parser.parse_args()
    if not args.project:
        parser.error(
            "no Vertex AI project configured; pass --project or set GOOGLE_CLOUD_PROJECT"
        )
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite one-shot result: {args.output}")

    print(f"Model: {MODEL}")
    print(f"Vertex project: {args.project}")
    print(f"Vertex location: {args.location}")
    print(f"Temperature: {TEMPERATURE}")
    print("Retries: disabled")

    client = genai.Client(
        vertexai=True,
        project=args.project,
        location=args.location,
        http_options=types.HttpOptions(
            api_version="v1", retry_options=types.HttpRetryOptions(attempts=1)
        ),
    )
    try:
        decisions: list[GuardianDecision] = []
        for index, case in enumerate(CASES, start=1):
            print(f"Running scenario {index}/6: {case.title}", flush=True)
            decisions.extend(run_case(client, case))
    finally:
        client.close()

    document = result_document(args.project, args.location, decisions)
    args.output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(document["metrics"], indent=2))
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
