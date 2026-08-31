import unittest
from datetime import datetime

from attention_guardian_benchmark import CASES, Decision, EventKind, evaluate


class CaseValidationTests(unittest.TestCase):
    def test_has_exactly_12_named_cases(self):
        self.assertEqual(len(CASES), 12)
        self.assertEqual(len({case.id for case in CASES}), 12)
        self.assertTrue(all(case.name.strip() for case in CASES))

    def test_each_case_has_three_to_six_ordered_events(self):
        for case in CASES:
            with self.subTest(case=case.id):
                self.assertGreaterEqual(len(case.events), 3)
                self.assertLessEqual(len(case.events), 6)
                timestamps = [datetime.fromisoformat(e.timestamp) for e in case.events]
                self.assertEqual(timestamps, sorted(timestamps))

    def test_each_case_contains_parent_state_and_follow_up_communication(self):
        for case in CASES:
            with self.subTest(case=case.id):
                kinds = [event.kind for event in case.events]
                self.assertIn(EventKind.PARENT_ACTION, kinds)
                self.assertGreaterEqual(
                    kinds.count(EventKind.SCHOOL_COMMUNICATION), 2
                )

    def test_every_event_id_is_unique(self):
        ids = [event.id for case in CASES for event in case.events]
        self.assertEqual(len(ids), len(set(ids)))

    def test_school_communications_have_valid_labels_and_exact_reasons(self):
        for case in CASES:
            self.assertGreater(len(case.school_communications), 0)
            for event in case.events:
                with self.subTest(event=event.id):
                    if event.kind is EventKind.SCHOOL_COMMUNICATION:
                        self.assertIn(event.decision, tuple(Decision))
                        self.assertIsInstance(event.reason, str)
                        self.assertTrue(event.reason.strip())
                    else:
                        self.assertIsNone(event.decision)
                        self.assertIsNone(event.reason)

    def test_expected_label_totals(self):
        school_events = [e for c in CASES for e in c.school_communications]
        self.assertEqual(len(school_events), 29)
        self.assertEqual(sum(e.decision is Decision.ATTENTION for e in school_events), 16)
        self.assertEqual(sum(e.decision is Decision.IGNORE for e in school_events), 13)


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.events = [event for case in CASES for event in case.school_communications]

    def test_perfect_predictions_score_perfectly(self):
        report = evaluate({event.id: event.decision for event in self.events})
        self.assertEqual(report.total, 29)
        self.assertEqual(report.correct, 29)
        self.assertEqual(report.accuracy, 1.0)
        self.assertEqual(report.attention_recall, 1.0)
        self.assertEqual(report.false_negatives, 0)
        self.assertEqual(report.false_positives, 0)

    def test_false_negative_is_reported_separately(self):
        predictions = {event.id: event.decision for event in self.events}
        attention_event = next(e for e in self.events if e.decision is Decision.ATTENTION)
        predictions[attention_event.id] = Decision.IGNORE
        report = evaluate(predictions)
        self.assertEqual(report.correct, 28)
        self.assertEqual(report.false_negatives, 1)
        self.assertEqual(report.false_positives, 0)
        self.assertLess(report.attention_recall, 1.0)

    def test_missing_unknown_and_invalid_predictions_are_rejected(self):
        predictions = {event.id: event.decision for event in self.events}
        removed_id = self.events[0].id
        predictions.pop(removed_id)
        with self.assertRaisesRegex(ValueError, "missing event IDs"):
            evaluate(predictions)

        predictions[removed_id] = Decision.ATTENTION
        predictions["not-an-event"] = Decision.IGNORE
        with self.assertRaisesRegex(ValueError, "unknown event IDs"):
            evaluate(predictions)

        predictions.pop("not-an-event")
        predictions[removed_id] = "MAYBE"
        with self.assertRaisesRegex(ValueError, "invalid decision"):
            evaluate(predictions)


if __name__ == "__main__":
    unittest.main()
