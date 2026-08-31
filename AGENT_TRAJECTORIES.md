# Agent Trajectories

These representative trajectories document observable inputs, structured state, saved model outputs, and final routing decisions. They do not reconstruct private chain-of-thought. The implementation asks Gemini for a short reason and updated structured state; those recorded fields are the only reconciliation reasoning shown here.

The implementation uses one fresh execution context per scenario, temperature 0, and no retry or verification pass. No external tools, human checkpoints, majority votes, or deterministic label corrections occur inside these trajectories.

## 1. Completed headphones task followed by a duplicate reminder

**Benchmark event:** primary case `required_item_duplicate`, event `c08e03` in [`attention_guardian_benchmark/cases.py`](attention_guardian_benchmark/cases.py).

### Agent instructions

The structured-context runner instructs the model to maintain a small structured record of school-related threads, update it from the current state and chronological event history, preserve unaffected state, and avoid inventing facts. For a school communication, it must update the state and decide whether the message creates, changes, reactivates, cancels, supersedes, or merely repeats a parent obligation. Source: [`run_iteration_1.py`](run_iteration_1.py).

### Incoming communication

> “Class reminder sent to every family: please send labeled headphones by Thursday.”

### Available prior or structured context

1. `c08e01`: The school asked the parent to send labeled headphones for Eli by Thursday.
2. `c08e02`: The parent sent the labeled headphones, and the teacher replied in the portal that they were received.

### Observable reconciliation or state reasoning

The implementation's `StructuredState` schema supports a thread with current obligations and explicit status. The parent event is processed as a state update without classification before the duplicate reminder is evaluated. The evidence therefore supports reconciliation of the request with both parent completion and school receipt confirmation.

The primary run did not persist per-event structured state, raw model response, or exact short reason. This document does not invent them. The recorded Guardian summary is 29/29, while the frozen expected label for `c08e03` is `IGNORE`; together these establish that the recorded Guardian decision for this event was `IGNORE`. Source: [`school_iteration_1_results.json`](results/school_iteration_1_results.json) and [`attention_guardian_benchmark/cases.py`](attention_guardian_benchmark/cases.py).

### Final model decision

`IGNORE`

### Final user-facing result

The duplicate reminder does not need to be surfaced as a current parent action because the headphones were sent and receipt was confirmed. The live demo still displays the actual result from each new API call; it does not hard-code this recorded decision.

### Calls and checkpoints

No tool calls, retries, verification pass, human checkpoint, or deterministic correction occurred. The primary summary did not preserve a raw per-event trajectory.

## 2. Meaningful schedule and time change

**Benchmark event:** stress scenario `corrected_concert_schedule`, event `ss04e03`. Full audit: [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

### Agent instructions

The stress Guardian uses the existing structured-context design. It asks the model to update the structured state first, then apply this decision definition: `ATTENTION` when the newest communication contains an unresolved parent obligation/action or a material new change the parent should know about; otherwise `IGNORE`. It returns a label, short reason, and updated state in the required JSON schema. Source: [`run_school_stress_guardian.py`](run_school_stress_guardian.py).

### Incoming communication

> “Correction: the October 22 concert starts at 7:00 PM, not 6:00 PM; student arrival is 6:30 PM.”

### Available prior or structured context

- The original concert started at 6:00 PM and required student arrival at 5:30 PM (`ss04e01`).
- The parent arranged transportation for the 5:30 PM arrival (`ss04e02`).
- The saved preceding state marked the 5:30 PM arrival obligation `completed` and the original 6:00 PM schedule change `acknowledged`.

### Observable reconciliation or state reasoning

The saved updated state:

- changed the original 5:30 PM arrival obligation from `completed` to `superseded`;
- added a new unresolved obligation to get the student to the concert by 6:30 PM;
- recorded the corrected 7:00 PM start and 6:30 PM arrival as an unacknowledged important change.

The saved model reason was: “This communication changes the time of a previously scheduled event, which reactivates a parent obligation to arrange transportation for the new time.” Source: the `ss04e03` audit and raw response in [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

### Final model decision

`ATTENTION`

### Final user-facing result

Surface the correction so the parent can update transportation for the new 6:30 PM arrival and 7:00 PM concert.

### Calls and checkpoints

No tool calls, retries, verification pass, human checkpoint, or deterministic correction occurred. The saved label and reason are the model's single recorded response.

## 3. Remaining cross-thread picture-payment failure

**Benchmark event:** stress scenario `simultaneous_trip_picture_library`, event `ss01e09`. Full audit: [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

### Agent instructions

The same stress Guardian instructions applied: update structured state from the chronological event, preserve relevant unaffected state, do not invent facts, and classify the newest communication using unresolved parent action or material new change as the `ATTENTION` criterion. Source: [`run_school_stress_guardian.py`](run_school_stress_guardian.py).

### Incoming communication

> “Grade reminder: field-trip forms, picture payments, and overdue library books are due soon.”

### Available prior or structured context

The saved preceding state correctly contained three distinct threads:

- field-trip permission form: `completed` after parent submission and school confirmation;
- picture-day Package B: `unresolved` because the parent reviewed it but did not pay or cancel;
- library book: `completed` after return and school check-in confirmation.

### Observable reconciliation or state reasoning

The model preserved those three thread states but added a separate `grade-broadcast` thread with no obligations. Its saved reason was: “The event is a generic reminder that repeats information about obligations already tracked in other threads. It introduces no new actions or changes.”

The state was accurate, but the model failed to ground the broad phrase “picture payments” to the unresolved Package B obligation. Source: the `ss01e09` preceding state, model reason, and raw response in [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

### Final model decision

`IGNORE` — incorrect; frozen expected decision: `ATTENTION`.

### Final user-facing result

The unresolved picture-payment action would not have been surfaced. This is the remaining recorded Guardian failure and demonstrates that structured state alone does not fully solve cross-thread grounding.

### Calls and checkpoints

No tool calls, retries, verification pass, human checkpoint, or deterministic correction occurred. The incorrect result was retained exactly as produced in the one-shot stress run.
