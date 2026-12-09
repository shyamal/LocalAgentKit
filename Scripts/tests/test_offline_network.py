import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("offline_network_analysis", ROOT / "Benchmarks/OfflineNetwork/analyze.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


class OfflineCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.run_id = str(uuid.uuid4()).upper()
        self.run = {"schemaVersion": 1, "runID": self.run_id, "pid": 12345, "status": "completed", "scope": "macos-pid-effective-pid-outbound-all-interfaces", "graceSeconds": 5, "phases": CHECK.PHASES.copy(), "captures": {}}
        self.events = []
        self.event("ready", 100)
        for index, phase in enumerate(CHECK.PHASES):
            start = 110+index*20
            self.event("phaseStarted", start, phase)
            self.event("phaseEnded", start+1, phase, status="completed", turns=2 if phase == "workload" else None)
            entry = {"command": ["sudo", "-n", "/usr/sbin/tcpdump", "-i", "pktap,all", "-n", "-l", "-q", "-tt", "--immediate-mode", "-k", "NPDI", "-s", "256", "-Q", "(pid=12345 or epid=12345) and dir=out"], "exitCode": 0, "readyWallSeconds": start-1, "stopWallSeconds": start+7}
            self.run["captures"][phase] = entry
            self.trace(phase, 0 if phase == "workload" else 1)
        self.event("finished", 220)

    def event(self, kind, seconds, phase=None, **extra):
        self.events.append({"schemaVersion": 1, "runID": self.run_id, "pid": 12345, "kind": kind, "phase": phase, "wallSeconds": seconds, "uptimeSeconds": seconds, **extra})

    def trace(self, phase, count, drops=0):
        text = f"tcpdump: listening on pktap,all\n{count} packets captured\n{count} packets received by filter\n{drops} packets dropped by kernel\n"
        body = "synthetic packet metadata\n" if count else ""
        if count and phase != "workload":
            index = CHECK.PHASES.index(phase)
            family, address = ("IP6", "::1") if phase.endswith("6") else ("IP", "127.0.0.1")
            body = f"{110+index*20+.5} (lo0, proc OfflineProbe:12345, out) {family} {address}.1234 > {address}.9: UDP, length 11\n"
        for suffix, content in [("stderr", text), ("stdout", body)]:
            data = content.encode(); (self.folder/(phase+"."+suffix)).write_bytes(data)
            self.run["captures"][phase][suffix+"SHA256"] = hashlib.sha256(data).hexdigest()

    def inspect(self):
        (self.folder/"run.json").write_text(json.dumps(self.run))
        (self.folder/"events.jsonl").write_text("".join(json.dumps(e)+"\n" for e in self.events))
        return CHECK.inspect(self.folder)

    def test_scoped_zero_never_certifies_m10(self):
        result = self.inspect()
        self.assertEqual(result["observation"], "no-app-process-packets-observed")
        self.assertFalse(result["M10Verified"])

    def test_workload_traffic_is_reported_not_ignored(self):
        self.trace("workload", 2)
        self.assertEqual(self.inspect()["observation"], "app-process-packets-observed")

    def test_each_missing_ipv4_or_ipv6_positive_control_is_inconclusive(self):
        for phase in CHECK.PHASES:
            if phase == "workload": continue
            self.trace(phase, 0)
            self.assertEqual(self.inspect()["observation"], "inconclusive")
            self.trace(phase, 1)

    def test_packet_loss_and_trace_tamper_fail_closed(self):
        self.trace("workload", 0, drops=1)
        self.assertEqual(self.inspect()["observation"], "inconclusive")
        self.trace("workload", 0)
        (self.folder/"workload.stderr").write_text("0 packets captured\n")
        self.assertEqual(self.inspect()["observation"], "inconclusive")

    def test_incomplete_failed_or_reordered_native_work_is_not_zero_proof(self):
        original = copy.deepcopy(self.events)
        for mutate in [lambda: self.events.pop(), lambda: self.events[6].update(status="failed"), lambda: self.events[5].update(pid=99), lambda: self.events[6].update(turns=0)]:
            self.events = copy.deepcopy(original)
            mutate()
            self.assertEqual(self.inspect()["observation"], "inconclusive")

    def test_scope_command_clocks_and_tail_are_checked(self):
        original = copy.deepcopy(self.run)
        for mutate in [lambda: self.run.update(status="incomplete"), lambda: self.run["captures"]["workload"].update(command=["tcpdump"]), lambda: self.run["captures"]["workload"].update(readyWallSeconds=999), lambda: self.run["captures"]["workload"].update(stopWallSeconds=152), lambda: self.run["captures"]["workload"].update(exitCode=1)]:
            self.run = copy.deepcopy(original)
            mutate()
            self.assertEqual(self.inspect()["observation"], "inconclusive")

    def test_missing_ambiguous_statistics_rejected(self):
        for text in ["", "0 packets captured\n", "0 packets captured\n0 packets captured\n0 packets dropped by kernel\n"]:
            with self.assertRaises(ValueError): CHECK.statistics(text)

    def test_wall_clock_jump_is_inconclusive(self):
        self.events[5]["wallSeconds"] += 1
        self.assertEqual(self.inspect()["observation"], "inconclusive")

    def test_malformed_native_output_keeps_an_inconclusive_report(self):
        self.inspect()
        for text in ['{"kind":', 'null\n', '[]\n', '{"kind":"ready"}\nnot-json\n']:
            (self.folder/"events.jsonl").write_text(text)
            result = CHECK.inspect(self.folder)
            self.assertEqual(result["observation"], "inconclusive")
            self.assertFalse(result["M10Verified"])
            self.assertIn("native event log unreadable or malformed", result["inconclusiveReasons"])

    def test_isolated_host_is_opt_in_and_never_certifies_full_m10(self):
        self.run["scope"] = CHECK.HOST_SCOPE
        for capture in self.run["captures"].values(): capture["command"] = CHECK.capture_command(12345, CHECK.HOST_SCOPE)
        self.assertEqual(self.inspect()["observation"], "inconclusive")
        self.run["isolationAcknowledged"] = True
        self.assertEqual(self.inspect()["observation"], "no-isolated-host-outbound-packets-observed")
        self.assertFalse(self.inspect()["M10Verified"])
        self.trace("workload", 1)
        self.assertEqual(self.inspect()["observation"], "isolated-host-outbound-packets-observed")

    def test_background_packets_cannot_impersonate_positive_controls(self):
        self.run["scope"] = CHECK.HOST_SCOPE
        self.run["isolationAcknowledged"] = True
        for capture in self.run["captures"].values(): capture["command"] = CHECK.capture_command(12345, CHECK.HOST_SCOPE)
        for phase in CHECK.PHASES:
            if phase == "workload": continue
            file = self.folder/(phase+".stdout")
            original = file.read_text()
            for changed in [original.replace(":12345", ":999"), original.replace("lo0", "en0"), original.replace("length 11", "length 10"), original.replace(".9:", ".10:"), original.replace(original.split()[0], "99999.0")]:
                file.write_text(changed)
                self.run["captures"][phase]["stdoutSHA256"] = hashlib.sha256(file.read_bytes()).hexdigest()
                self.assertEqual(self.inspect()["observation"], "inconclusive")
            file.write_text(original)
            self.run["captures"][phase]["stdoutSHA256"] = hashlib.sha256(file.read_bytes()).hexdigest()

class RunnerPrivilegeTests(unittest.TestCase):
    def load_runner(self):
        import sys
        path = str(ROOT / "Benchmarks/OfflineNetwork")
        sys.path.insert(0, path)
        self.addCleanup(lambda: sys.path.remove(path))
        spec = importlib.util.spec_from_file_location("offline_network_runner", Path(path) / "run.py")
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        return runner

    def test_unavailable_capture_never_starts_sdk_and_stays_inconclusive(self):
        from unittest.mock import patch
        import subprocess
        runner = self.load_runner()
        with tempfile.TemporaryDirectory() as tmp:
            probe = Path(tmp)/"probe"
            probe.write_bytes(b"synthetic fixture, not executable")
            output = Path(tmp)/"report"
            with patch.object(runner.os, "geteuid", return_value=501), patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)), patch.object(runner.subprocess, "Popen") as native, patch("builtins.print"):
                self.assertEqual(runner.run(probe, output), 2)
                native.assert_not_called()
            result = json.loads((output/"summary.json").read_text())
            self.assertEqual(result["observation"], "inconclusive")
            self.assertFalse(result["M10Verified"])
            self.assertFalse((output/"events.jsonl").exists())

    def test_root_cannot_launch_sdk_workload(self):
        from unittest.mock import patch
        runner = self.load_runner()
        with patch.object(runner.os, "geteuid", return_value=0):
            with self.assertRaises(ValueError): runner.run("unused", "unused")

    def test_broad_capture_requires_acknowledgment_before_any_subprocess(self):
        from unittest.mock import patch
        runner = self.load_runner()
        with patch.object(runner.subprocess, "run") as commands, patch.object(runner.subprocess, "Popen") as processes:
            with self.assertRaisesRegex(ValueError, "acknowledge"):
                runner.run("unused", "unused", CHECK.HOST_SCOPE)
            commands.assert_not_called()
            processes.assert_not_called()

    def test_unterminated_native_output_is_bounded(self):
        from unittest.mock import Mock, patch
        runner = self.load_runner()
        channel = runner.Channel.__new__(runner.Channel)
        channel.pending = b""
        channel.stream = Mock()
        channel.selector = Mock()
        channel.selector.select.return_value = [True]
        with patch.object(runner.os, "read", return_value=b"x"*4096):
            with self.assertRaisesRegex(ValueError, "64 KiB"):
                channel.line(1)

class RecordedAppCaptureTests(unittest.TestCase):
    def test_recorded_zero_retains_excluded_traffic_and_open_m10_gate(self):
        folder = ROOT / "Benchmarks/OfflineNetwork/results/macos-app-process-2026-12-09"
        result = CHECK.inspect(folder)
        self.assertEqual(result["runID"], "BB1BEB8C-15C7-414A-A22F-C3D138FDA50C")
        self.assertEqual(result["observation"], "no-app-process-packets-observed")
        self.assertEqual(result["outboundPacketCounts"]["workload"], 0)
        self.assertEqual(result["metadataFilteredPacketCounts"]["workload"], 95)
        self.assertFalse(result["M10Verified"])

class PrimaryAttributionTests(unittest.TestCase):
    def load_attribution(self):
        import sys
        path = str(ROOT / "Benchmarks/OfflineNetwork")
        sys.path.insert(0, path)
        self.addCleanup(lambda: sys.path.remove(path))
        spec = importlib.util.spec_from_file_location("offline_primary_attribution", Path(path)/"attribution.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_parentheses_and_truncated_labels_are_not_lost(self):
        module = self.load_attribution()
        text = "\n".join([
            "100.1 (en0, proc Synthetic (Role:22, out) IP 192.0.2.1.1 > 192.0.2.2.2: UDP, length 1",
            "100.2 (en0, proc Synthetic (Role):23, out) IP6 ::1.1 > ::1.2: UDP, length 1",
            "100.3 (lo0, proc OfflineProbe:99, out) IP 127.0.0.1.1 > 127.0.0.1.9: UDP, length 11",
            "100.4 (en0, out) IP something",
            "100.5 (en0, proc unknown:-1, out) IP something",
        ])
        counts = module.primary_pid_counts(text, 99)
        self.assertEqual(counts, {"probePrimaryPIDPackets": 1, "otherPrimaryPIDPackets": 2, "unparsedOrUnknownPrimaryPIDLines": 2})
        encoded = json.dumps(counts)
        self.assertNotIn("Synthetic", encoded)
        self.assertNotIn("192.0.2", encoded)

    def test_effective_pid_is_not_mistaken_for_primary_pid(self):
        module = self.load_attribution()
        text = "\n".join([
            "100.1 (en0, proc Synthetic:42, eproc Delegate:99, out) IP fixture",
            "100.2 (en0, proc :0, eproc Delegate:99, out) IP fixture",
            "100.3 (en0, proc Probe:99, eproc Other:42, out) IP fixture",
        ])
        self.assertEqual(module.primary_pid_counts(text, 99), {
            "probePrimaryPIDPackets": 1, "otherPrimaryPIDPackets": 1,
            "unparsedOrUnknownPrimaryPIDLines": 1})

class PairedCaptureTests(unittest.TestCase):
    def setUp(self):
        import sys
        path = str(ROOT / "Benchmarks/OfflineNetwork")
        sys.path.insert(0, path)
        self.addCleanup(lambda: sys.path.remove(path))
        spec = importlib.util.spec_from_file_location("offline_paired_capture", Path(path)/"paired.py")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        run_id = str(uuid.uuid4()).upper()
        self.runs, self.reports = {}, {}
        for name, scope in [("app", CHECK.APP_SCOPE), ("host", CHECK.HOST_SCOPE)]:
            (self.folder/name).mkdir()
            self.runs[name] = {"runID": run_id, "pid": 123, "probeSHA256": "ab"*32, "captures": {p: {"readyWallSeconds": 2 if name == "app" else 1, "stopWallSeconds": 8 if name == "app" else 9} for p in CHECK.PHASES}}
            self.reports[name] = {"runID": run_id, "captureScope": scope, "inconclusiveReasons": [], "outboundPacketCounts": {p: 0 if p == "workload" else 1 for p in CHECK.PHASES}}
            (self.folder/name/"events.jsonl").write_text("identical native transcript fixture\n")

    def analyze(self):
        from unittest.mock import patch
        for name, run in self.runs.items():
            (self.folder/name/"run.json").write_text(json.dumps(run))
        with patch.object(self.module, "inspect", side_effect=lambda path: self.reports[path.name]):
            return self.module.analyze_pair(self.folder)

    def test_same_run_classification_never_claims_full_m10(self):
        for app, host, expected in [(0, 0, "no-outbound-packets-in-observed-windows"), (0, 92, "host-traffic-with-unresolved-delegation"), (1, 92, "app-or-effective-pid-packets-observed")]:
            self.reports["app"]["outboundPacketCounts"]["workload"] = app
            self.reports["host"]["outboundPacketCounts"]["workload"] = host
            result = self.analyze()
            self.assertTrue(result["sameRunValidated"])
            self.assertEqual(result["observation"], expected)
            self.assertFalse(result["M10Verified"])

    def test_separate_runs_pids_binaries_and_transcripts_cannot_be_combined(self):
        original = copy.deepcopy(self.runs)
        for key, value in [("runID", str(uuid.uuid4())), ("pid", 999), ("probeSHA256", "cd"*32)]:
            self.runs = copy.deepcopy(original)
            self.runs["host"][key] = value
            self.assertEqual(self.analyze()["observation"], "inconclusive")
        self.runs = copy.deepcopy(original)
        (self.folder/"host/events.jsonl").write_text("different native transcript\n")
        self.assertFalse(self.analyze()["sameRunValidated"])

    def test_host_must_enclose_app_and_counts_must_be_consistent(self):
        self.runs["host"]["captures"]["workload"]["readyWallSeconds"] = 3
        self.assertFalse(self.analyze()["sameRunValidated"])
        self.runs["host"]["captures"]["workload"]["readyWallSeconds"] = 1
        self.reports["app"]["outboundPacketCounts"]["workload"] = 1
        self.assertEqual(self.analyze()["observation"], "inconclusive")

    def test_partial_scope_or_capture_failure_is_inconclusive(self):
        self.reports["host"]["inconclusiveReasons"] = ["missing control"]
        self.assertEqual(self.analyze()["observation"], "inconclusive")
        self.reports["host"]["inconclusiveReasons"] = []
        self.reports["host"]["captureScope"] = CHECK.APP_SCOPE
        self.assertFalse(self.analyze()["sameRunValidated"])

    def test_missing_isolation_or_root_is_rejected_before_any_subprocess(self):
        from unittest.mock import patch
        with patch.object(self.module.subprocess, "run") as commands, patch.object(self.module.subprocess, "Popen") as processes:
            with self.assertRaisesRegex(ValueError, "acknowledge"):
                self.module.run_pair("unused", "unused")
            with patch.object(self.module.os, "geteuid", return_value=0):
                with self.assertRaisesRegex(ValueError, "root"):
                    self.module.run_pair("unused", "unused", True)
            commands.assert_not_called()
            processes.assert_not_called()
