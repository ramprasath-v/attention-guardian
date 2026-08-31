"""One-shot history-only Gemini baseline for the frozen school stress benchmark."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from google import genai
from google.genai import types

from school_stress_benchmark import CASES, Decision, Event, EventKind


MODEL = "gemini-2.5-pro"
TEMPERATURE = 0
OUTPUT_PATH = Path("results/school_stress_baseline_results.json")
QUESTION = """Does this require the parent's attention right now?

Decision rule:
ATTENTION if the newest communication contains:
1. an unresolved parent obligation/action, OR
2. a material new change the parent should know about.
IGNORE otherwise.

Return exactly ATTENTION or IGNORE, followed by one short reason."""
LABEL_PATTERN = re.compile(r"^\s*(ATTENTION|IGNORE)\b(.*)$", re.DOTALL)


@dataclass(frozen=True)
class BaselineDecision:
    case_id: str
    case_title: str
    event: Event
    preceding_history: tuple[Event, ...]
    model_label: Decision | None
    model_reason: str
    raw_response: str

    @property
    def correct(self) -> bool:
        return self.model_label is self.event.decision


def parse_response(text: str) -> tuple[Decision | None, str]:
    """Parse a leading label without repairing or otherwise changing output."""

    match = LABEL_PATTERN.match(text)
    if not match:
        return None, text.strip() or "(empty response)"
    reason = match.group(2).lstrip(" \t\r\n,:;.-")
    return Decision(match.group(1)), reason or "(no reason provided)"


def gcloud_project() -> str | None:
    result = subprocess.run(
        ["gcloud", "config", "get", "project"],
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def event_dict(event: Event) -> dict[str, str]:
    return {
        "event_id": event.id,
        "timestamp": event.timestamp,
        "event_type": event.kind.value,
        "thread_id": event.thread,
        "text": event.text,
    }


def run_case(client: genai.Client, case) -> list[BaselineDecision]:
    # A fresh chat provides normal chronological history and scenario isolation.
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(temperature=TEMPERATURE),
    )
    preceding_history: list[Event] = []
    decisions: list[BaselineDecision] = []

    for event in case.events:
        if event.kind is EventKind.PARENT_ACTION:
            chat.send_message(f"Parent action or acknowledgment:\n{event.text}")
        else:
            response = chat.send_message(
                f"School communication:\n{event.text}\n\n{QUESTION}"
            )
            raw_response = response.text or ""
            model_label, model_reason = parse_response(raw_response)
            decisions.append(
                BaselineDecision(
                    case.id,
                    case.title,
                    event,
                    tuple(preceding_history),
                    model_label,
                    model_reason,
                    raw_response,
                )
            )
        preceding_history.append(event)

    return decisions


def metrics(decisions: list[BaselineDecision]) -> dict[str, object]:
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
    project: str, location: str, decisions: list[BaselineDecision]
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
                "raw_model_response": item.raw_response,
            }
        )

    return {
        "system": "history-only baseline",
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
        decisions: list[BaselineDecision] = []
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
