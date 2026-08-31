"""Compare baseline and structured-context behavior on benchmark case c08."""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from google import genai
from google.genai import types

from attention_guardian_benchmark import CASES, Decision, EventKind
from run_gemini_baseline import QUESTION, gcloud_project, parse_response
from run_iteration_1 import ParentUpdate, SchoolDecision, StructuredState, common_prompt


MODEL = "gemini-2.5-pro"
EXPECTED_PROJECT = "attention-guardian-1788066184"
CASE_ID = "required_item_duplicate"
FINAL_EVENT_ID = "c08e03"


@dataclass(frozen=True)
class ComparisonResult:
    decision: Decision | None
    reason: str
    seconds: float


def make_client(project: str, location: str) -> genai.Client:
    return genai.Client(
        vertexai=True,
        project=project,
        location=location,
        http_options=types.HttpOptions(
            api_version="v1",
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def run_baseline(case, project: str, location: str) -> ComparisonResult:
    client = make_client(project, location)
    try:
        chat = client.chats.create(
            model=MODEL,
            config=types.GenerateContentConfig(temperature=0),
        )
        final_result: ComparisonResult | None = None

        for event in case.events:
            if event.kind is EventKind.PARENT_ACTION:
                chat.send_message(f"Parent action or acknowledgment:\n{event.text}")
                continue

            started = time.perf_counter()
            response = chat.send_message(
                f"School communication:\n{event.text}\n\n{QUESTION}"
            )
            elapsed = time.perf_counter() - started
            decision, reason = parse_response(response.text or "")
            if event.id == FINAL_EVENT_ID:
                final_result = ComparisonResult(decision, reason, elapsed)

        if final_result is None:
            raise RuntimeError(f"final event {FINAL_EVENT_ID} was not processed")
        return final_result
    finally:
        client.close()


def run_guardian(case, project: str, location: str) -> ComparisonResult:
    client = make_client(project, location)
    try:
        chat = client.chats.create(model=MODEL)
        state = StructuredState()
        final_result: ComparisonResult | None = None

        for event in case.events:
            if event.kind is EventKind.PARENT_ACTION:
                response = chat.send_message(
                    common_prompt(state, event)
                    + """

Update the structured state to reflect this parent action or acknowledgment.
Do not classify it as ATTENTION or IGNORE. Return only the updated state in the required JSON shape.""",
                    config=types.GenerateContentConfig(
                        temperature=0,
                        response_mime_type="application/json",
                        response_schema=ParentUpdate,
                    ),
                )
                state = ParentUpdate.model_validate_json(
                    response.text or ""
                ).updated_state
                continue

            started = time.perf_counter()
            response = chat.send_message(
                common_prompt(state, event)
                + """

First update the structured state for this school communication. Then decide whether the new communication requires the parent's attention right now based on whether it creates, changes, reactivates, cancels, supersedes, or merely repeats a parent obligation.

Return ATTENTION or IGNORE, one short reason, and the updated structured state in the required JSON shape.""",
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=SchoolDecision,
                ),
            )
            elapsed = time.perf_counter() - started
            result = SchoolDecision.model_validate_json(response.text or "")
            state = result.updated_state
            if event.id == FINAL_EVENT_ID:
                final_result = ComparisonResult(
                    Decision(result.label), result.reason, elapsed
                )

        if final_result is None:
            raise RuntimeError(f"final event {FINAL_EVENT_ID} was not processed")
        return final_result
    finally:
        client.close()


def label(result: ComparisonResult) -> str:
    return result.decision.value if result.decision else "UNPARSEABLE"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project",
        default=os.getenv("GOOGLE_CLOUD_PROJECT") or gcloud_project(),
    )
    parser.add_argument(
        "--location",
        default=os.getenv("GOOGLE_CLOUD_LOCATION", "global"),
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

    case = next(case for case in CASES if case.id == CASE_ID)
    final_event = next(event for event in case.events if event.id == FINAL_EVENT_ID)
    assert final_event.decision is Decision.IGNORE

    with ThreadPoolExecutor(max_workers=2) as executor:
        baseline_future = executor.submit(
            run_baseline, case, args.project, args.location
        )
        guardian_future = executor.submit(
            run_guardian, case, args.project, args.location
        )
        baseline = baseline_future.result()
        guardian = guardian_future.result()

    print("=== C08 LIVE COMPARISON ===")
    print(f"\nFinal message:\n{final_event.text}")
    print("\nExpected: IGNORE")
    print("\nBASELINE")
    print(f"Decision: {label(baseline)}")
    print(f"Reason: {baseline.reason}")
    print(f"Time: {baseline.seconds:.2f} seconds")
    print("\nATTENTION GUARDIAN")
    print(f"Decision: {label(guardian)}")
    print(f"Reason: {guardian.reason}")
    print(f"Time: {guardian.seconds:.2f} seconds")
    print("\nRESULT")
    print(
        "Baseline reproduced original failure: "
        f"{'YES' if baseline.decision is Decision.ATTENTION else 'NO'}"
    )
    print(
        "Guardian correct: "
        f"{'YES' if guardian.decision is Decision.IGNORE else 'NO'}"
    )


if __name__ == "__main__":
    main()
