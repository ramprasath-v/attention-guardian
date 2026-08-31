# Attention Guardian

Attention Guardian decides whether a new school communication still requires a parent's attention by reconciling it against what has already been completed, acknowledged, corrected, or remains unresolved.

## Problem and Intended User

Parents and caregivers receive repeated school messages even after completing the requested action. The real question is not only whether the newest message sounds actionable, but whether it creates an unresolved obligation or material change given the full history.

Attention Guardian is intended for a parent-facing school communication inbox or notification layer. It distinguishes cases such as:

- a submitted permission form followed by a stale reminder: `IGNORE`;
- an unpaid selected picture package: `ATTENTION`; and
- a completed field trip followed by a new departure time: `ATTENTION`.

The submitted prototype routes attention only. It does not send messages, submit forms, make payments, or take other consequential external actions.

## What Existed Before the Hackathon

The submission builds on reusable technologies that were not created for this hackathon: Python, Google Vertex AI and Gemini 2.5 Pro, the Google Gen AI SDK, Pydantic, and Python's standard-library HTTP server. FastAPI is not used by this repository.

The repository supports treating the Attention Guardian workflow, synthetic school benchmarks, history-only and structured-context evaluation runners, tests, demo, saved result artifacts, agent trajectories, and submission documentation as artifacts of this submission. It does not contain reliable creation-date or historical-provenance records, so no more specific claim is made about exactly when each artifact was created.

## Agent Design

Both systems use Gemini 2.5 Pro through Vertex at temperature 0.

The history-only baseline receives ordinary chronological school communications and parent actions. Attention Guardian uses the same model but externalizes evolving task context:

```text
new chronological event
→ update structured school-thread and obligation context
→ reconcile parent actions, school confirmations, and corrections
→ test for an unresolved obligation or material new change
→ ATTENTION or IGNORE
```

The structured state contains school-related threads, current obligations, and important changes. Context-only parent events update state but are not classified. The final design uses no retrieval layer, second model, majority vote, verification pass, retry loop, or deterministic label override. The implementation is in [`run_iteration_1.py`](run_iteration_1.py); the history-only comparison is in [`run_gemini_baseline.py`](run_gemini_baseline.py).

## Evaluation

### Primary school benchmark

The primary benchmark contains 12 scenarios and 29 classified decisions.

| Metric | History-only baseline | Attention Guardian | Recorded evidence |
|---|---:|---:|---|
| Correct | 24/29 | 29/29 | [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |
| Accuracy | 82.8% | 100.0% | [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |
| ATTENTION recall | 93.8% | 100.0% | [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |
| False negatives | 1 | 0 | [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |
| False positives | 4 | 0 | [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |

### Harder frozen stress test

The stress benchmark was frozen before either system was executed. It contains 6 scenarios, 72 events, 51 classified decisions, 23 `ATTENTION` labels, 28 `IGNORE` labels, and 21 context-only events. Those counts and the full per-decision audits are recorded in [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json) and [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

| Metric | History-only baseline | Attention Guardian | Recorded evidence |
|---|---:|---:|---|
| Correct | 47/51 | 50/51 | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |
| Accuracy | 92.16% | 98.04% | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |
| ATTENTION recall | 95.65% | 95.65% | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |
| IGNORE recall | 89.29% | 100.00% | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |
| False negatives | 1 | 1 | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |
| False positives / unnecessary alerts | 3 | 0 | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |

On the recorded stress run, structured context improved accuracy by 5.88 percentage points and reduced false-positive alerts from 3 to 0. It did not produce perfect performance. Source: [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json) and [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

These are limited synthetic school benchmarks, not a claim of universal performance. Live model output can vary even at temperature 0.

## Improvement Changelog

| Stage | Experiment | Recorded result | Learning | Evidence |
|---|---|---:|---|---|
| Baseline | Gemini 2.5 Pro with chronological history | 24/29 = 82.8% | History alone produced 1 false negative and 4 false positives. | [`school_baseline_results.json`](results/school_baseline_results.json) |
| Structured task context | Same Gemini model with externalized thread and obligation state | 29/29 = 100.0% | Structured context eliminated the observed primary-benchmark errors. | [`school_iteration_1_results.json`](results/school_iteration_1_results.json) |
| Lifecycle-label ablation | Remove explicit lifecycle-status labels | 29/29 = 100.0% | Explicit completed/unresolved labels were not necessary for the observed primary result; structured context generally appears to be the useful intervention. | [`school_ablation_results.json`](results/school_ablation_results.json) |
| Removed experiment | Add an explicit novelty/state-delta mechanism | Performance worsened; removed | The mechanism was not retained in the final architecture. No standalone result JSON for this removed experiment is present in `results/`. | Project experiment record; no retained result artifact |
| Final frozen stress test | Run history-only and structured-context systems once on harder cases | 47/51 = 92.16% → 50/51 = 98.04%; false positives 3 → 0 | The improvement persisted primarily by removing unnecessary alerts. | [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json) |

## Challenging Case

A concert was originally scheduled for 6:00 PM with student arrival at 5:30 PM. After the parent arranged transportation, the school corrected the schedule to a 7:00 PM start and 6:30 PM arrival. Attention Guardian superseded the old arrival obligation, created a new unresolved 6:30 PM obligation, and returned `ATTENTION`. The saved model reason states that the changed time reactivated the transportation obligation. Source: event `ss04e03` and its full audit in [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

This case matters because completion of the original planning task should not suppress a genuine later schedule change.

## Main Failure Mode

The remaining stress-test error was event `ss01e09`, a grade-wide reminder mentioning field-trip forms, picture payments, and library books. The saved structured state correctly marked the field-trip form and library return complete while keeping the picture-package payment/cancellation obligation unresolved. The model nevertheless returned `IGNORE`, treating the broadcast as a generic repeat. Source: the `ss01e09` audit, including preceding state and raw model response, in [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

The observed failure mode is cross-thread grounding: maintaining the correct state does not guarantee that a broad later message will be associated with the relevant unresolved thread.

## Hot Take

> **Structure changed. The model did not.**

The evidence does not show that structured state is always required. It shows that, on these school benchmarks, externalizing evolving task context made the same strong model's attention decisions more reliable. The primary and stress claims are recorded in [`school_baseline_results.json`](results/school_baseline_results.json), [`school_iteration_1_results.json`](results/school_iteration_1_results.json), [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json), and [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json).

## Reproduction Guide

### Clean environment

- Python 3.11 is the validated local runtime (`Python 3.11.15` during this submission pass). The source uses Python 3.10+ syntax, so Python 3.10 is the minimum supported language level inferred from the code.
- Install the Google Cloud CLI separately and use a Google account authorized for Vertex AI in the project you choose for reproduction.
- The Vertex AI API must already be enabled for the project, and the account must have permission to invoke Gemini models.
- Never commit Google credentials, access tokens, service-account keys, or other secrets.

Create and activate a clean virtual environment, then install the pinned dependencies:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

All submitted evaluation data is synthetic and included in [`attention_guardian_benchmark/`](attention_guardian_benchmark/) and [`school_stress_benchmark/`](school_stress_benchmark/). No external dataset is required to reproduce either benchmark.

Choose a Google Cloud project to which you have Vertex AI access, configure it explicitly, and authenticate Application Default Credentials:

```bash
export GOOGLE_CLOUD_PROJECT="your-google-cloud-project-id"
export GOOGLE_CLOUD_LOCATION="global"
gcloud auth application-default login
gcloud auth application-default set-quota-project "$GOOGLE_CLOUD_PROJECT"
```

The runners require an explicit project through `GOOGLE_CLOUD_PROJECT` or `--project`; they do not silently use the active `gcloud` project. The checked-in recorded results were produced with project `attention-guardian-1788066184`, but judges do not need access to that project.

Run the primary history-only baseline and structured-context Guardian/final solution:

```bash
python run_gemini_baseline.py --project "$GOOGLE_CLOUD_PROJECT" --location "$GOOGLE_CLOUD_LOCATION"
python run_iteration_1.py --project "$GOOGLE_CLOUD_PROJECT" --location "$GOOGLE_CLOUD_LOCATION"
```

The first command runs the primary history-only baseline. The second runs the primary structured-context Guardian/final solution. Expected recorded summaries are 24/29 (82.8%, FN=1, FP=4) for the baseline and 29/29 (100.0%, FN=0, FP=0) for Guardian. Sources: [`school_baseline_results.json`](results/school_baseline_results.json) and [`school_iteration_1_results.json`](results/school_iteration_1_results.json). A fresh live run can vary and must not be retried merely to reproduce the recorded outcome.

Run deterministic benchmark and repository validation without any model calls:

```bash
python -m unittest tests.test_benchmark -v
python -m unittest tests.test_school_stress_benchmark -v
python -m unittest discover -s tests -v
```

Expected current summary: 22 tests pass. The primary evaluator tests validate 12 cases and 29 decisions; the stress tests validate 6 scenarios, 72 events, and 51 decisions.

Run the stress comparison once per system and send fresh output to disposable paths:

```bash
python run_school_stress_baseline.py --project "$GOOGLE_CLOUD_PROJECT" --location "$GOOGLE_CLOUD_LOCATION" --output /tmp/attention_guardian_stress_baseline.json
python run_school_stress_guardian.py --project "$GOOGLE_CLOUD_PROJECT" --location "$GOOGLE_CLOUD_LOCATION" --output /tmp/attention_guardian_stress_guardian.json
```

The runners refuse to overwrite any existing output file. Their defaults remain the checked-in evidence paths, so use new temporary paths as shown above to preserve [`school_stress_baseline_results.json`](results/school_stress_baseline_results.json) and [`school_stress_guardian_results.json`](results/school_stress_guardian_results.json). Run each system once; do not retry unexpected decisions. The recorded expected summaries are 47/51 (92.16%, FN=1, FP=3) and 50/51 (98.04%, FN=1, FP=0), respectively.

Run the live comparison demo:

```bash
python -m demo.app --project attention-guardian-1788066184 --location global
```

Then open `http://127.0.0.1:8000`.

### Runtime and API cost

The checked-in result files do not record aggregate elapsed time, request token counts, or billing data, so a reliable runtime or dollar-cost estimate cannot be established from repository evidence. Runtime depends on Vertex response latency and the number of chronological events. To calculate cost for a new run, record input and output token usage for every request, then apply the current Vertex Gemini 2.5 Pro input and output rates for the configured location. Do not infer cost from request count alone.

## Agent Trajectories

Representative evidence-backed trajectories are documented in [`AGENT_TRAJECTORIES.md`](AGENT_TRAJECTORIES.md). The stress trajectories cite saved preceding state, model reasons, and raw responses. The primary headphones result did not retain a per-event raw response, and that limitation is marked explicitly.

## Data, Privacy, and Safety

- All benchmark school communications are synthetic.
- No private student, parent, teacher, or school data is required for the submitted evaluation.
- The demo performs attention routing/classification; it does not take consequential external actions.
- Credentials, access tokens, service-account keys, and other private secrets must not be included in source, benchmark fixtures, prompts, results, screenshots, or submission materials.
- A production system handling real school communications would require appropriate access controls, retention limits, consent, and review beyond this prototype.
