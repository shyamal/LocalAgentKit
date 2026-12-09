"""Local feedback instrumentation, with injected clocks and no native generation."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("timer", Path(__file__).parents[1] / "onboarding_timer.py")
TIMER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TIMER)


class OnboardingTimerTests(unittest.TestCase):
    def metadata(self, mode="scripted", fresh=True):
        return {"modelMode": mode, "freshProjectReported": fresh}

    def test_success_keeps_mode_and_unrounded_elapsed(self):
        for mode in ("scripted", "native"):
            report = TIMER.make_report(self.metadata(mode), 0, 1_800_000_000_001, 0, 1_800_000_000_001, "success")
            self.assertEqual(report["metadata"]["modelMode"], mode)
            self.assertGreater(report["elapsedWallSeconds"], 1800)
            self.assertTrue(report["eligibleReportedM12Sample"])
            self.assertNotIn("targetPassed", report)

    def test_incomplete_interrupted_and_existing_project_are_not_success_samples(self):
        for outcome in ("incomplete", "interrupted"):
            report = TIMER.make_report(self.metadata(), 0, 5, 0, 5, outcome)
            self.assertFalse(report["eligibleReportedM12Sample"])
        report = TIMER.make_report(self.metadata(fresh=False), 0, 5, 0, 5, "success")
        self.assertFalse(report["eligibleReportedM12Sample"])

    def test_clock_jump_or_backwards_clock_cannot_earn_eligibility(self):
        for clocks in [(0, 10_000_000_000, 0, 1), (10, 1, 0, 1), (0, 1, 10, 1)]:
            report = TIMER.make_report(self.metadata(), *clocks, "success")
            self.assertFalse(report["clockConsistent"])
            self.assertFalse(report["eligibleReportedM12Sample"])

    def test_invalid_clock_samples_and_outcomes_fail(self):
        for value in (float("nan"), -1, True, 1.5):
            with self.assertRaises(ValueError):
                TIMER.make_report(self.metadata(), value, 1, 0, 1, "success")
        with self.assertRaises(ValueError):
            TIMER.make_report(self.metadata(), 0, 1, 0, 1, "build-success")

    def test_record_includes_retry_time_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            answers = iter(["", "build passed", "success"])
            report = TIMER.record(self.metadata(), output, read=lambda _: next(answers),
                                  wall_clock=iter([0, 7_000_000_000]).__next__,
                                  monotonic_clock=iter([0, 7_000_000_000]).__next__)
            self.assertEqual(report["elapsedWallSeconds"], 7)
            self.assertEqual(json.loads(output.read_text())["outcome"], "success")
            previous = output.read_bytes()
            with self.assertRaises(FileExistsError):
                TIMER.record(self.metadata(), output)
            self.assertEqual(output.read_bytes(), previous)

    def test_interrupt_retains_incomplete_attempt(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            def read(prompt):
                if prompt.startswith("Ready?"):
                    return ""
                raise KeyboardInterrupt
            report = TIMER.record(self.metadata(), output, read=read,
                                  wall_clock=iter([0, 1_000_000_000]).__next__,
                                  monotonic_clock=iter([0, 1_000_000_000]).__next__)
            self.assertEqual(report["outcome"], "interrupted")
            self.assertFalse(report["eligibleReportedM12Sample"])

    def test_cli_rejects_unsafe_metadata_before_creating_file(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "unused.json"
            with self.assertRaises(SystemExit), patch("sys.stderr"):
                TIMER.main(["--output", str(output), "--mode", "native", "--entry", "clone",
                            "--project", "fresh", "--familiarity", "maintainer", "--cache", "unknown",
                            "--sdk-revision", "private\nvalue"])
            self.assertFalse(output.exists())
