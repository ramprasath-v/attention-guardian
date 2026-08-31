"""Attention Guardian Iteration 1: Gemini with explicit structured state."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field

from attention_guardian_benchmark import CASES, Decision, Event, EventKind


MODEL = "gemini-2.5-pro"
EXPECTED_PROJECT = "attention-guardian-1788066184"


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
class IterationDecision:
    case_id: str
    case_name: str
    event: Event
    prior_events: tuple[Event, ...]
    decision_state: StructuredState
    model_label: Decision | None
    model_reason: str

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


def common_prompt(state: StructuredState, event: Event) -> str:
    return f"""Maintain a small structured record of school-related threads.
Update the state using only the current state, the new event, and this conversation's prior event history. Preserve relevant unaffected state. Do not invent facts.

Current structured state:
{state.model_dump_json(indent=2)}

New event:
{event_payload(event)}
"""


def run_case(client: genai.Client, case) -> list[IterationDecision]:
    # A new chat and empty state enforce complete isolation between cases.
    chat = client.chats.create(model=MODEL)
    state = StructuredState()
    prior_events: list[Event] = []
    decisions: list[IterationDecision] = []

    for event in case.events:
        if event.kind is EventKind.PARENT_ACTION:
            prompt = common_prompt(state, event) + """

Update the structured state to reflect this parent action or acknowledgment.
Do not classify it as ATTENTION or IGNORE. Return only the updated state in the required JSON shape."""
            response = chat.send_message(
                prompt,
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=ParentUpdate,
                ),
            )
            update = ParentUpdate.model_validate_json(response.text or "")
            state = update.updated_state
        else:
            prompt = common_prompt(state, event) + """

First update the structured state for this school communication. Then decide whether the new communication requires the parent's attention right now based on whether it creates, changes, reactivates, cancels, supersedes, or merely repeats a parent obligation.

Return ATTENTION or IGNORE, one short reason, and the updated structured state in the required JSON shape."""
            response = chat.send_message(
                prompt,
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=SchoolDecision,
                ),
            )
            try:
                result = SchoolDecision.model_validate_json(response.text or "")
            except ValueError:
                decisions.append(
                    IterationDecision(
                        case.id,
                        case.name,
                        event,
                        tuple(prior_events),
                        state,
                        None,
                        (response.text or "").strip() or "(empty response)",
                    )
                )
            else:
                state = result.updated_state
                decisions.append(
                    IterationDecision(
                        case.id,
                        case.name,
                        event,
                        tuple(prior_events),
                        state,
                        Decision(result.label),
                        result.reason,
                    )
                )
        prior_events.append(event)

    return decisions


def event_line(event: Event) -> str:
    source = "SCHOOL" if event.kind is EventKind.SCHOOL_COMMUNICATION else "PARENT"
    return f"[{event.timestamp}] {source}: {event.text}"


def print_report(decisions: list[IterationDecision]) -> None:
    total = len(decisions)
    correct = sum(item.correct for item in decisions)
    expected_attention = sum(
        item.event.decision is Decision.ATTENTION for item in decisions
    )
    true_positives = sum(
        item.event.decision is Decision.ATTENTION
        and item.model_label is Decision.ATTENTION
        for item in decisions
    )
    false_negatives = sum(
        item.event.decision is Decision.ATTENTION
        and item.model_label is not Decision.ATTENTION
        for item in decisions
    )
    false_positives = sum(
        item.event.decision is Decision.IGNORE
        and item.model_label is Decision.ATTENTION
        for item in decisions
    )

    print("\nIteration 1 raw results")
    print(f"Total decisions: {total}")
    print(f"Correct decisions: {correct}")
    print(f"Accuracy: {correct / total:.1%}")
    print(f"Expected ATTENTION: {expected_attention}")
    print(f"ATTENTION recall: {true_positives / expected_attention:.1%}")
    print(f"False negatives: {false_negatives}")
    print(f"False positives: {false_positives}")

    print("\nAccuracy by case")
    for case in CASES:
        case_results = [item for item in decisions if item.case_id == case.id]
        case_correct = sum(item.correct for item in case_results)
        print(
            f"- {case.name}: {case_correct}/{len(case_results)} "
            f"({case_correct / len(case_results):.1%})"
        )

    incorrect = [item for item in decisions if not item.correct]
    print(f"\nIncorrect decisions ({len(incorrect)})")
    if not incorrect:
        print("None")
    for item in incorrect:
        print(f"\nCase: {item.case_name}")
        print(f"Event: {item.event.id} — {item.event.text}")
        print("Relevant prior events:")
        if item.prior_events:
            for prior in item.prior_events:
                print(f"  - {event_line(prior)}")
        else:
            print("  (none)")
        print("Current structured state before decision:")
        print(item.decision_state.model_dump_json(indent=2))
        print(f"Expected label: {item.event.decision.value}")
        print(
            "Model label: "
            f"{item.model_label.value if item.model_label else 'UNPARSEABLE'}"
        )
        print(f"Model reason: {item.model_reason}")

    print("\nDirect comparison")
    print("Baseline:")
    print("24/29")
    print("82.8%")
    print("FN=1")
    print("FP=4")
    print("\nIteration 1:")
    print(f"{correct}/{total}")
    print(f"{correct / total:.1%}")
    print(f"FN={false_negatives}")
    print(f"FP={false_positives}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=os.getenv("GOOGLE_CLOUD_PROJECT") or gcloud_project(),
        help="Vertex project (defaults to GOOGLE_CLOUD_PROJECT or active gcloud project)",
    )
    parser.add_argument(
        "--location",
        default=os.getenv("GOOGLE_CLOUD_LOCATION", "global"),
        help="Vertex location (defaults to GOOGLE_CLOUD_LOCATION or global)",
    )
    args = parser.parse_args()
    if not args.project:
        parser.error(
            "no Vertex AI project found; configure gcloud or set GOOGLE_CLOUD_PROJECT"
        )
    if args.project != EXPECTED_PROJECT:
        raise RuntimeError(
            f"Wrong Vertex project: {args.project}\n"
            f"Expected: {EXPECTED_PROJECT}\n"
            "Refusing to run Attention Guardian against another Google Cloud project."
        )

    print(f"Model: {MODEL}")
    print(f"Vertex project: {args.project}")
    print(f"Vertex location: {args.location}")
    print("Temperature: 0")
    print("Retries: disabled")

    client = genai.Client(
        vertexai=True,
        project=args.project,
        location=args.location,
        http_options=types.HttpOptions(
            api_version="v1",
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    try:
        decisions: list[IterationDecision] = []
        for index, case in enumerate(CASES, start=1):
            print(f"Running case {index}/12: {case.name}", flush=True)
            decisions.extend(run_case(client, case))
        print_report(decisions)
    finally:
        client.close()


if __name__ == "__main__":
    main()
