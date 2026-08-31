# School Stress Benchmark

This isolated benchmark tests school communication timelines that are longer and
more stateful than the existing 12-scenario benchmark. It does not replace or
modify that benchmark, its runners, its results, or the demo.

## Decision rule

A school communication is `ATTENTION` when it contains an unresolved parent
obligation/action or a material new change the parent should know about. It is
`IGNORE` when it contains neither.

Completion is never inferred without evidence. Explicit parent action and school
confirmation can establish completion. Corrections supersede earlier details,
similar obligations remain distinct, and a completed obligation becomes active
again only when a genuinely new requirement is introduced.

Parent actions are context-only events: they preserve evidence in the timeline
but receive no decision or rationale. Every school communication has a frozen
decision and rationale.

## Frozen fixture

`CASES` is an immutable tuple containing exactly six `BenchmarkCase` values.
Cases and events are frozen dataclasses, each event sequence is a tuple, and all
expected decisions and rationales are literal fixture data in `cases.py`.
`BENCHMARK_VERSION` identifies this pre-model-run snapshot. Any future fixture
change should be treated as a new benchmark version, not tuning of this one.

No model runner is included. Running this package or its tests makes no network
or Gemini calls.

## Local tests

From the repository root:

```bash
python -m unittest tests.test_school_stress_benchmark
```

To run the repository's complete suite:

```bash
python -m unittest discover -s tests -v
```
