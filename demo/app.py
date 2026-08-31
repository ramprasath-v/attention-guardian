"""Minimal local web demo for Attention Guardian."""

from __future__ import annotations

import argparse
import json
import os
import re
import threading
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from attention_guardian_benchmark import CASES, Decision, Event, EventKind
from run_c08_compare import (
    CASE_ID as C08_CASE_ID,
    FINAL_EVENT_ID as C08_FINAL_EVENT_ID,
    label as comparison_label,
    run_baseline as run_c08_baseline,
    run_guardian as run_c08_guardian,
)
from run_iteration_1 import (
    MODEL,
    ParentUpdate,
    SchoolDecision,
    StructuredState,
    common_prompt,
    gcloud_project,
)


EXPECTED_PROJECT = "attention-guardian-1788066184"
STATIC_DIR = Path(__file__).with_name("static")
SCHOOL = EventKind.SCHOOL_COMMUNICATION
PARENT = EventKind.PARENT_ACTION

SCENARIO: tuple[Event, ...] = (
    Event(
        id="demo-e1",
        timestamp="Step 1",
        kind=SCHOOL,
        thread="field-trip",
        text="Field trip is Friday. Permission form must be submitted by Wednesday.",
    ),
    Event(
        id="demo-e2",
        timestamp="Step 2",
        kind=PARENT,
        thread="field-trip",
        text="Permission form submitted.",
    ),
    Event(
        id="demo-e3",
        timestamp="Step 3",
        kind=SCHOOL,
        thread="field-trip",
        text=(
            "Reminder: Field trip permission forms are due today. "
            "Please submit your child's form."
        ),
    ),
    Event(
        id="demo-e4",
        timestamp="Step 4",
        kind=SCHOOL,
        thread="field-trip",
        text=(
            "UPDATE: Friday's field trip will now depart at 7:30 AM instead "
            "of 9:00 AM. Students must arrive by 7:15 AM."
        ),
    ),
)


def validate_project(project: str) -> None:
    """Refuse to construct a Vertex client for any other project."""

    if project != EXPECTED_PROJECT:
        raise RuntimeError(
            f"Wrong Vertex project: {project}\n"
            f"Expected: {EXPECTED_PROJECT}\n"
            "Refusing to run Attention Guardian against another Google Cloud project."
        )


def state_dict(state: StructuredState) -> dict[str, Any]:
    return state.model_dump(mode="json")


def event_dict(event: Event) -> dict[str, str]:
    return {
        "id": event.id,
        "step": event.timestamp,
        "source": "School" if event.kind is SCHOOL else "Parent",
        "kind": event.kind.value,
        "thread": event.thread,
        "text": event.text,
    }


def action_from_state(state: StructuredState, event_id: str) -> dict[str, Any] | None:
    """Surface a current-event obligation or unacknowledged important change."""

    for thread in state.threads:
        for obligation in thread.current_obligations:
            if (
                obligation.source_event == event_id
                and obligation.status == "unresolved"
                and obligation.requires_parent_action
            ):
                return {
                    "description": obligation.description,
                    "deadline": obligation.deadline,
                }
        for change in thread.important_changes:
            if change.source_event == event_id and not change.acknowledged:
                deadline_match = re.search(
                    r"\bby\s+([^.,;]+)", change.description, flags=re.IGNORECASE
                )
                return {
                    "description": change.description,
                    "deadline": (
                        deadline_match.group(1).strip() if deadline_match else None
                    ),
                }
    return None


@dataclass
class DemoEngine:
    client: genai.Client

    def __post_init__(self) -> None:
        self.lock = threading.Lock()
        self.reset()

    def reset(self) -> dict[str, Any]:
        with getattr(self, "lock", threading.Lock()):
            self.chat = self.client.chats.create(model=MODEL)
            self.state = StructuredState()
            self.next_index = 0
            self.feed: list[dict[str, str]] = []
            self.latest: dict[str, Any] | None = None
            self.transition = {
                "previous_state": state_dict(self.state),
                "updated_state": state_dict(self.state),
            }
            return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        return {
            "feed": self.feed,
            "state": state_dict(self.state),
            "latest": self.latest,
            "transition": self.transition,
            "progress": self.next_index,
            "total_events": len(SCENARIO),
            "next_event": (
                event_dict(SCENARIO[self.next_index])
                if self.next_index < len(SCENARIO)
                else None
            ),
            "complete": self.next_index >= len(SCENARIO),
        }

    def next_event(self) -> dict[str, Any]:
        with self.lock:
            if self.next_index >= len(SCENARIO):
                return self.snapshot()

            event = SCENARIO[self.next_index]
            previous_state = self.state.model_copy(deep=True)

            if event.kind is PARENT:
                response = self.chat.send_message(
                    common_prompt(self.state, event)
                    + """

Update the structured state to reflect this parent action or acknowledgment.
Do not classify it as ATTENTION or IGNORE. Return only the updated state in the required JSON shape.""",
                    config=types.GenerateContentConfig(
                        temperature=0,
                        response_mime_type="application/json",
                        response_schema=ParentUpdate,
                    ),
                )
                update = ParentUpdate.model_validate_json(response.text or "")
                self.state = update.updated_state
                self.latest = {
                    "kind": "state_update",
                    "label": None,
                    "reason": "Parent action recorded. No classification requested.",
                    "action": None,
                }
            else:
                response = self.chat.send_message(
                    common_prompt(self.state, event)
                    + """

First update the structured state for this school communication. Then decide whether the new communication requires the parent's attention right now based on whether it creates, changes, reactivates, cancels, supersedes, or merely repeats a parent obligation.

Return ATTENTION or IGNORE, one short reason, and the updated structured state in the required JSON shape.""",
                    config=types.GenerateContentConfig(
                        temperature=0,
                        response_mime_type="application/json",
                        response_schema=SchoolDecision,
                    ),
                )
                decision = SchoolDecision.model_validate_json(response.text or "")
                self.state = decision.updated_state
                self.latest = {
                    "kind": "decision",
                    "label": decision.label,
                    "reason": decision.reason,
                    "action": action_from_state(self.state, event.id),
                }

            self.feed.append(event_dict(event))
            self.next_index += 1
            self.transition = {
                "previous_state": state_dict(previous_state),
                "updated_state": state_dict(self.state),
            }
            return self.snapshot()


ENGINE: DemoEngine | None = None
VERTEX_PROJECT: str | None = None
VERTEX_LOCATION: str | None = None
C08_CASE = next(case for case in CASES if case.id == C08_CASE_ID)
C08_FINAL_EVENT = next(
    event for event in C08_CASE.events if event.id == C08_FINAL_EVENT_ID
)


def comparison_payload(side: str) -> dict[str, Any]:
    """Run one c08 path using its existing implementation and format the result."""

    if VERTEX_PROJECT is None or VERTEX_LOCATION is None:
        raise RuntimeError("Vertex configuration is not initialized")
    validate_project(VERTEX_PROJECT)

    runner = run_c08_baseline if side == "baseline" else run_c08_guardian
    result = runner(C08_CASE, VERTEX_PROJECT, VERTEX_LOCATION)
    predicted = comparison_label(result)
    expected = C08_FINAL_EVENT.decision
    assert expected is Decision.IGNORE
    return {
        "side": side,
        "decision": predicted,
        "reason": result.reason,
        "seconds": round(result.seconds, 2),
        "expected": expected.value,
        "correct": result.decision is expected,
    }


class DemoHandler(BaseHTTPRequestHandler):
    server_version = "AttentionGuardianDemo/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[demo] {self.address_string()} {format % args}")

    def send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_static(self, filename: str, content_type: str) -> None:
        path = STATIC_DIR / filename
        if not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self.send_static("index.html", "text/html; charset=utf-8")
        elif self.path == "/styles.css":
            self.send_static("styles.css", "text/css; charset=utf-8")
        elif self.path == "/app.js":
            self.send_static("app.js", "text/javascript; charset=utf-8")
        elif self.path == "/api/state":
            assert ENGINE is not None
            self.send_json(ENGINE.snapshot())
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        try:
            if self.path == "/api/c08/baseline":
                self.send_json(comparison_payload("baseline"))
            elif self.path == "/api/c08/guardian":
                self.send_json(comparison_payload("guardian"))
            elif self.path == "/api/next":
                assert ENGINE is not None
                self.send_json(ENGINE.next_event())
            elif self.path == "/api/reset":
                assert ENGINE is not None
                self.send_json(ENGINE.reset())
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except Exception as error:
            self.send_json(
                {"error": f"{type(error).__name__}: {error}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )


def main() -> None:
    global ENGINE, VERTEX_LOCATION, VERTEX_PROJECT

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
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
    validate_project(args.project)
    VERTEX_PROJECT = args.project
    VERTEX_LOCATION = args.location

    print(f"Vertex project: {args.project}")
    print(f"Model: {MODEL} · Temperature: 0 · Retries: disabled")
    client = genai.Client(
        vertexai=True,
        project=args.project,
        location=args.location,
        http_options=types.HttpOptions(
            api_version="v1",
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    ENGINE = DemoEngine(client)
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"Attention Guardian demo: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        client.close()


if __name__ == "__main__":
    main()
