import unittest
from dataclasses import FrozenInstanceError
from datetime import datetime

from school_stress_benchmark import (
    CASES,
    Decision,
    EventKind,
    StressPattern,
    evaluate,
)


class SchoolStressCaseValidationTests(unittest.TestCase):
    def test_has_exactly_six_scenarios(self):
        self.assertEqual(len(CASES), 6)
        self.assertTrue(all(case.title.strip() for case in CASES))

    def test_each_scenario_has_ten_to_fifteen_chronological_events(self):
        for case in CASES:
            with self.subTest(case=case.id):
                self.assertGreaterEqual(len(case.events), 10)
                self.assertLessEqual(len(case.events), 15)
                timestamps = [
                    datetime.fromisoformat(event.timestamp) for event in case.events
                ]
                self.assertEqual(timestamps, sorted(timestamps))

    def test_case_and_event_ids_are_unique(self):
        case_ids = [case.id for case in CASES]
        event_ids = [event.id for case in CASES for event in case.events]
        self.assertEqual(len(case_ids), len(set(case_ids)))
        self.assertEqual(len(event_ids), len(set(event_ids)))

    def test_decisions_and_rationales_are_valid_and_context_is_unlabeled(self):
        for case in CASES:
            for event in case.events:
                with self.subTest(event=event.id):
                    if event.kind is EventKind.SCHOOL_COMMUNICATION:
                        self.assertIn(event.decision, tuple(Decision))
                        self.assertIsInstance(event.rationale, str)
                        self.assertTrue(event.rationale.strip())
                    else:
                        self.assertIs(event.kind, EventKind.PARENT_ACTION)
                        self.assertIsNone(event.decision)
                        self.assertIsNone(event.rationale)

    def test_context_only_events_exist_in_every_scenario(self):
        for case in CASES:
            with self.subTest(case=case.id):
                self.assertGreater(len(case.context_events), 0)

    def test_all_six_stress_patterns_are_represented_once(self):
        patterns = [case.stress_pattern for case in CASES]
        self.assertEqual(set(patterns), set(StressPattern))
        self.assertEqual(len(patterns), len(set(patterns)))

    def test_fixture_containers_and_records_are_frozen(self):
        self.assertIsInstance(CASES, tuple)
        self.assertTrue(all(isinstance(case.events, tuple) for case in CASES))
        with self.assertRaises(FrozenInstanceError):
            CASES[0].title = "changed"
        with self.assertRaises(FrozenInstanceError):
            CASES[0].events[0].decision = Decision.IGNORE
        with self.assertRaises(FrozenInstanceError):
            CASES[0].events[0].rationale = "changed"


class SchoolStressEvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.events = [event for case in CASES for event in case.decision_events]
        self.predictions = {event.id: event.decision for event in self.events}

    def test_perfect_frozen_predictions_score_perfectly(self):
        report = evaluate(self.predictions)
        self.assertEqual(report.total, len(self.events))
        self.assertEqual(report.correct, len(self.events))
        self.assertEqual(report.accuracy, 1.0)
        self.assertEqual(report.attention_recall, 1.0)
        self.assertEqual(report.false_negatives, 0)
        self.assertEqual(report.false_positives, 0)

    def test_evaluator_is_deterministic_and_input_order_independent(self):
        first = evaluate(self.predictions)
        reversed_predictions = dict(reversed(tuple(self.predictions.items())))
        second = evaluate(reversed_predictions)
        third = evaluate(self.predictions)
        self.assertEqual(first, second)
        self.assertEqual(first, third)

    def test_missing_unknown_and_invalid_predictions_are_rejected(self):
        predictions = dict(self.predictions)
        removed_id = self.events[0].id
        predictions.pop(removed_id)
        with self.assertRaisesRegex(ValueError, "missing event IDs"):
            evaluate(predictions)

        predictions[removed_id] = Decision.ATTENTION
        predictions["unknown-school-event"] = Decision.IGNORE
        with self.assertRaisesRegex(ValueError, "unknown event IDs"):
            evaluate(predictions)

        predictions.pop("unknown-school-event")
        predictions[removed_id] = "MAYBE"
        with self.assertRaisesRegex(ValueError, "invalid decision"):
            evaluate(predictions)


if __name__ == "__main__":
    unittest.main()
