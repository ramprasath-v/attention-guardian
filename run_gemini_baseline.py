"""Run the plain Gemini 2.5 Pro baseline against the benchmark.

Each case gets a fresh chat. The chat receives events one at a time, so only the
normal conversation history within that case is available to the model.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from dataclasses import dataclass

from google import genai
from google.genai import types

from attention_guardian_benchmark import CASES, Decision, Event, EventKind


MODEL = "gemini-2.5-pro"
EXPECTED_PROJECT = "attention-guardian-1788066184"
QUESTION = """Does this require the parent's attention right now?
Return exactly ATTENTION or IGNORE, followed by one short reason."""
LABEL_PATTERN = re.compile(r"^\s*(ATTENTION|IGNORE)\b(.*)$", re.DOTALL)


@dataclass(frozen=True)
class BaselineDecision:
    case_name: str
    event: Event
    prior_events: tuple[Event, ...]
    model_label: Decision | None
    model_reason: str
    raw_response: str

    @property
    def correct(self) -> bool:
        return self.model_label is self.event.decision


def parse_response(text: str) -> tuple[Decision | None, str]:
    """Parse only a leading ATTENTION or IGNORE label; never repair an answer."""

    match = LABEL_PATTERN.match(text)
    if not match:
        return None, text.strip() or "(empty response)"
    reason = match.group(2).lstrip(" \t\r\n,:;.-")
    return Decision(match.group(1)), reason or "(no reason provided)"


def gcloud_project() -> str | None:
    """Read the active gcloud project without changing local configuration."""

    result = subprocess.run(
        ["gcloud", "config", "get", "project"],
        check=False,
        capture_output=True,
        text=True,
    )
    project = result.stdout.strip()
    return project or None


def run_case(client: genai.Client, case) -> list[BaselineDecision]:
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(temperature=0),
    )
    prior_events: list[Event] = []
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
                    case_name=case.name,
                    event=event,
                    prior_events=tuple(prior_events),
                    model_label=model_label,
                    model_reason=model_reason,
                    raw_response=raw_response,
                )
            )
        prior_events.append(event)

    return decisions


def event_line(event: Event) -> str:
    source = "SCHOOL" if event.kind is EventKind.SCHOOL_COMMUNICATION else "PARENT"
    return f"[{event.timestamp}] {source}: {event.text}"


def print_report(decisions: list[BaselineDecision]) -> None:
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

    print("\nGemini 2.5 Pro baseline results")
    print(f"Total labeled decisions: {total}")
    print(f"Correct decisions: {correct}")
    print(f"Overall accuracy: {correct / total:.1%}")
    print(f"Total expected ATTENTION: {expected_attention}")
    print(f"ATTENTION recall: {true_positives / expected_attention:.1%}")
    print(f"False negatives: {false_negatives}")
    print(f"False positives: {false_positives}")

    print("\nAccuracy by case")
    for case in CASES:
        case_decisions = [item for item in decisions if item.case_name == case.name]
        case_correct = sum(item.correct for item in case_decisions)
        print(
            f"- {case.name}: {case_correct}/{len(case_decisions)} "
            f"({case_correct / len(case_decisions):.1%})"
        )

    incorrect = [item for item in decisions if not item.correct]
    print(f"\nIncorrect decisions ({len(incorrect)})")
    if not incorrect:
        print("None")
        return

    for item in incorrect:
        print(f"\nCase: {item.case_name}")
        print(f"Communication/event: {item.event.id} — {item.event.text}")
        print("Relevant prior event history:")
        if item.prior_events:
            for prior in item.prior_events:
                print(f"  - {event_line(prior)}")
        else:
            print("  (none)")
        print(f"Expected label: {item.event.decision.value}")
        print(
            "Model label: "
            f"{item.model_label.value if item.model_label else 'UNPARSEABLE'}"
        )
        print(f"Model reason: {item.model_reason}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=os.getenv("GOOGLE_CLOUD_PROJECT") or gcloud_project(),
        help="Vertex AI project (defaults to GOOGLE_CLOUD_PROJECT or active gcloud project)",
    )
    parser.add_argument(
        "--location",
        default=os.getenv("GOOGLE_CLOUD_LOCATION", "global"),
        help="Vertex AI location (defaults to GOOGLE_CLOUD_LOCATION or global)",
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
        decisions: list[BaselineDecision] = []
        for index, case in enumerate(CASES, start=1):
            print(f"Running case {index}/12: {case.name}", flush=True)
            decisions.extend(run_case(client, case))
        print_report(decisions)
    finally:
        client.close()


if __name__ == "__main__":
    main()
