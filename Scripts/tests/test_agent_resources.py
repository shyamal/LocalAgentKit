import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("agent_resources", ROOT / "Benchmarks/AgentResources/inspect.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AgentResourceChecks(unittest.TestCase):
    def setUp(self):
        self.workload = ROOT / "Benchmarks/AgentResources/workload.json"
        self.run_id = str(uuid.uuid4()).upper()
        self.events = []
        self.add("started", 0, metadata={"configuration": "Release", "secondsPerPhase": "300", "intervalSeconds": "1", "workloadSHA256": hashlib.sha256(self.workload.read_bytes()).hexdigest()})
        for index, phase in enumerate(MODULE.PHASES):
            start = index * 300
            self.add("phaseStarted", start, phase=phase, snapshot=self.snapshot())
            for second in range(1, 300):
                self.add("sample", start+second, phase=phase, snapshot=self.snapshot())
            if index:
                self.add("session", start+299, phase=phase, latencySeconds=2, session={"turns": 4, "tools": 3, "modelCalls": 5, "approvals": 1, "retrieved": True, "checklist": True, "saved": True})
            self.add("phaseEnded", start+300, phase=phase, snapshot=self.snapshot())
        self.add("finished", 1200)

    def snapshot(self):
        return {"thermal": "nominal", "batteryLevel": .8, "batteryState": "unplugged", "lowPowerMode": False, "footprintBytes": 100, "foreground": True, "brightness": .5}

    def add(self, kind, elapsed, **fields):
        self.events.append({"schemaVersion": 1, "runID": self.run_id, "sequence": len(self.events), "kind": kind, "elapsedSeconds": elapsed, **fields})

    def inspect(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp)/"events.jsonl"
            report.write_text("".join(json.dumps(e)+"\n" for e in self.events))
            return MODULE.inspect(self.workload, report, self.run_id)

    def test_complete_observational_report(self):
        result = self.inspect()
        self.assertTrue(result["batteryEligible"])
        self.assertEqual(result["phases"]["agent1"]["observedBatteryPercentagePointDrop"], 0)
        self.assertIn("not energy", result["limits"])

    def test_charging_or_unknown_readings_never_produce_drain(self):
        original = copy.deepcopy(self.events)
        for field, value in [("batteryState", "charging"), ("batteryLevel", None), ("brightness", None), ("foreground", False), ("thermal", "unknown")]:
            self.events = copy.deepcopy(original)
            self.events[1]["snapshot"][field] = value
            result = self.inspect()
            self.assertFalse(result["batteryEligible"])
            self.assertNotIn("observedBatteryPercentagePointDrop", result["phases"]["idle"])

    def test_partial_and_cancelled_are_ineligible(self):
        self.events = self.events[:100]
        self.assertFalse(self.inspect()["batteryEligible"])
        self.add("cancelled", 100)
        self.assertFalse(self.inspect()["complete"])

    def test_identity_clock_and_late_events_rejected(self):
        original = copy.deepcopy(self.events)
        for field, value in [("runID", str(uuid.uuid4())), ("sequence", 40), ("elapsedSeconds", -1)]:
            self.events = copy.deepcopy(original)
            self.events[2][field] = value
            with self.assertRaises(ValueError): self.inspect()
        self.events = copy.deepcopy(original)
        self.add("sample", 1201, phase="agent3", snapshot=self.snapshot())
        with self.assertRaises(ValueError): self.inspect()

    def test_sampling_gap_and_battery_increase_are_ineligible(self):
        self.events[2]["snapshot"]["batteryLevel"] = .9
        self.events = [e for e in self.events if not (5 <= e["elapsedSeconds"] <= 15)]
        for index, event in enumerate(self.events): event["sequence"] = index
        result = self.inspect()
        self.assertFalse(result["batteryEligible"])
        self.assertIn("battery level increased", result["ineligibleReasons"])
        self.assertIn("idle: sampling gap", result["ineligibleReasons"])

    def test_failed_session_and_premature_finish_rejected(self):
        session = next(e for e in self.events if e["kind"] == "session")
        session["session"]["saved"] = False
        with self.assertRaises(ValueError): self.inspect()
        self.events = self.events[:1]
        self.add("finished", 1)
        with self.assertRaises(ValueError): self.inspect()

    def test_debug_and_smoke_cannot_qualify(self):
        self.events[0]["metadata"]["configuration"] = "Debug"
        self.events[0]["metadata"]["secondsPerPhase"] = "15"
        self.assertFalse(self.inspect()["batteryEligible"])

    def test_legacy_failed_battery_attempt_remains_replayable(self):
        folder = ROOT / "Benchmarks/AgentResources/results/iphone-battery-refused-2026-12-07"
        result = MODULE.inspect(folder / "workload.json", folder / "events.jsonl", "96BF4872-9798-46AE-8936-189A1C2DC6A9")
        self.assertFalse(result["complete"])
        self.assertFalse(result["batteryEligible"])
        self.assertNotIn("observedBatteryPercentagePointDrop", result["phases"]["idle"])

    def test_refusal_diagnostics_and_sustained_smoke_cannot_qualify(self):
        self.events = self.events[:20]
        self.events[0]["metadata"]["secondsPerPhase"] = "60"
        self.add("interrupted", 20, metadata={"failedTurn": "Find synthetic notes", "failureCategory": "guardrailRefusal"})
        result = self.inspect()
        self.assertFalse(result["batteryEligible"])
        self.assertEqual(result["failureTurn"], "Find synthetic notes")
        self.assertEqual(result["failureCategory"], "guardrailRefusal")
