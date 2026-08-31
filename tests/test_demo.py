import unittest

from demo.app import EXPECTED_PROJECT, SCENARIO, action_from_state, validate_project
from attention_guardian_benchmark import EventKind
from run_iteration_1 import ImportantChange, StructuredState, ThreadState


class DemoContractTests(unittest.TestCase):
    def test_scenario_has_four_events_and_one_parent_update(self):
        self.assertEqual(len(SCENARIO), 4)
        self.assertEqual(
            sum(event.kind is EventKind.PARENT_ACTION for event in SCENARIO), 1
        )

    def test_project_guard_accepts_only_attention_guardian(self):
        validate_project(EXPECTED_PROJECT)
        with self.assertRaisesRegex(RuntimeError, "Refusing to run"):
            validate_project("some-other-project")

    def test_unacknowledged_change_surfaces_arrival_requirement(self):
        state = StructuredState(
            threads=[
                ThreadState(
                    thread_id="trip",
                    topic="Field trip",
                    important_changes=[
                        ImportantChange(
                            description="Students must arrive by 7:15 AM.",
                            acknowledged=False,
                            source_event="event-4",
                        )
                    ],
                )
            ]
        )
        action = action_from_state(state, "event-4")
        self.assertIsNotNone(action)
        self.assertEqual(action["deadline"], "7:15 AM")


if __name__ == "__main__":
    unittest.main()
