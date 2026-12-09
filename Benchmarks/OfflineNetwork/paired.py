#!/usr/bin/env python3
"""Paired same-run captures. All-process observation requires explicit isolation acknowledgment."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from analyze import APP_SCOPE, HOST_SCOPE, PHASES, capture_command, inspect
from run import Channel, stop_capture


class Capture:
    def __init__(self, folder, manifest, phase, pid):
        self.folder, self.manifest, self.phase = folder, manifest, phase
        self.entry = {"command": capture_command(pid, manifest["scope"])}
        self.process = self.channel = self.packets = self.messages = None

    def __enter__(self):
        try:
            self.packets = (self.folder/(self.phase+".stdout")).open("wb")
            self.messages = (self.folder/(self.phase+".stderr")).open("wb")
            self.process = subprocess.Popen(self.entry["command"], stdout=self.packets, stderr=subprocess.PIPE)
            self.channel = Channel(self.process.stderr)
            deadline = time.monotonic()+10
            while True:
                remaining = deadline-time.monotonic()
                if remaining <= 0: raise TimeoutError("capture readiness watchdog expired")
                line = self.channel.line(remaining)
                self.messages.write(line); self.messages.flush()
                if b"listening on pktap" in line: break
            self.entry["readyWallSeconds"] = time.time()
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        self.entry["stopWallSeconds"] = time.time()
        try:
            if self.process:
                try: self.entry["exitCode"] = stop_capture(self.process)
                except Exception:
                    if self.process.poll() is None: self.manifest["cleanupRequiredPID"] = self.process.pid
                    raise
        finally:
            try:
                if self.channel and self.messages:
                    self.messages.write(self.channel.pending)
                    if self.process.poll() is not None: self.messages.write(self.process.stderr.read())
            finally:
                if self.channel: self.channel.close()
                if self.process and self.process.stderr: self.process.stderr.close()
                if self.messages: self.messages.close()
                if self.packets: self.packets.close()
                for suffix in ("stdout", "stderr"):
                    path = self.folder/(self.phase+"."+suffix)
                    if path.exists(): self.entry[suffix+"SHA256"] = hashlib.sha256(path.read_bytes()).hexdigest()
                self.manifest["captures"][self.phase] = self.entry


def analyze_pair(folder):
    folder = Path(folder)
    app = inspect(folder/"app")
    host = inspect(folder/"host")
    app_run = json.loads((folder/"app/run.json").read_text())
    host_run = json.loads((folder/"host/run.json").read_text())
    reasons = ["app: "+x for x in app["inconclusiveReasons"]] + ["host: "+x for x in host["inconclusiveReasons"]]
    if app["captureScope"] != APP_SCOPE or host["captureScope"] != HOST_SCOPE:
        reasons.append("paired capture scopes differ from protocol")
    for key in ("runID", "pid", "probeSHA256"):
        if not app_run.get(key) or app_run.get(key) != host_run.get(key): reasons.append("paired "+key+" mismatch")
    if (folder/"app/events.jsonl").read_bytes() != (folder/"host/events.jsonl").read_bytes(): reasons.append("native transcripts differ")
    for phase in PHASES:
        a = app_run.get("captures", {}).get(phase, {})
        h = host_run.get("captures", {}).get(phase, {})
        try:
            if not (h["readyWallSeconds"] <= a["readyWallSeconds"] <= a["stopWallSeconds"] <= h["stopWallSeconds"]):
                reasons.append(phase+": host window does not contain app window")
            if app["outboundPacketCounts"][phase] > host["outboundPacketCounts"][phase]:
                reasons.append(phase+": app count exceeds enclosing host capture")
        except KeyError: reasons.append(phase+": incomplete paired window")
    a = app["outboundPacketCounts"].get("workload")
    h = host["outboundPacketCounts"].get("workload")
    if reasons: observation = "inconclusive"
    elif a: observation = "app-or-effective-pid-packets-observed"
    elif h: observation = "host-traffic-with-unresolved-delegation"
    else: observation = "no-outbound-packets-in-observed-windows"
    return {"schemaVersion": 1, "runID": app["runID"], "observation": observation,
        "sameRunValidated": not reasons, "appEffectivePIDWorkloadPackets": a,
        "hostWorkloadPackets": h, "inconclusiveReasons": reasons, "M10Verified": False,
        "limits": ["Effective-PID affiliation is packet metadata, not complete SDK causality or executable attestation.",
                   "Host packets without matching app/effective PID can still be delegated work; no baseline subtraction or unrelated-traffic assumption.",
                   "This bounded synthetic workload does not complete platform/adapter coverage or non-loopback path controls."]}


def run_pair(probe, output, acknowledge_isolated_host=False):
    if not acknowledge_isolated_host: raise ValueError("Paired capture requires --acknowledge-isolated-host in a dedicated test environment")
    if os.geteuid() == 0: raise ValueError("The SDK and controller must not run as root")
    probe = Path(probe).resolve(strict=True)
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    os.chmod(output, 0o700)
    run_id = str(uuid.uuid4()).upper()
    streams = {}
    for name, scope in [("app", APP_SCOPE), ("host", HOST_SCOPE)]:
        (output/name).mkdir(mode=0o700)
        streams[name] = {"schemaVersion": 1, "runID": run_id, "scope": scope,
            "status": "incomplete", "isolationAcknowledged": name == "host", "graceSeconds": 5,
            "phases": [], "captures": {}, "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest()}
    events = []
    native = channel = None
    failure = None
    try:
        if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode:
            raise PermissionError("Run sudo -v in your Terminal, then run paired.py there without sudo")
        with (output/"native.stderr").open("wb") as errors:
            native = subprocess.Popen([str(probe), run_id], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
            channel = Channel(native.stdout)
            def event():
                line = channel.line(90)
                events.append(line)
                value = json.loads(line)
                if value.get("runID") != run_id or value.get("pid") != native.pid: raise ValueError("native identity mismatch")
                return value
            if event().get("kind") != "ready": raise ValueError("native readiness missing")
            for stream in streams.values(): stream["pid"] = native.pid
            for phase in PHASES:
                with ExitStack() as stack:
                    # Host starts first and stops last, enclosing the app capture.
                    stack.enter_context(Capture(output/"host", streams["host"], phase, native.pid))
                    stack.enter_context(Capture(output/"app", streams["app"], phase, native.pid))
                    native.stdin.write((phase+"\n").encode()); native.stdin.flush()
                    begin = event()
                    if (begin.get("kind"), begin.get("phase")) != ("phaseStarted", phase): raise ValueError("unexpected native start")
                    end = event()
                    if (end.get("kind"), end.get("phase"), end.get("status")) != ("phaseEnded", phase, "completed"): raise ValueError("native phase failed; no retries")
                    time.sleep(5 if phase == "workload" else .25)
                for stream in streams.values(): stream["phases"].append(phase)
            native.stdin.write(b"finish\n"); native.stdin.flush()
            if event().get("kind") != "finished" or native.wait(timeout=5) != 0: raise ValueError("native completion missing")
            for stream in streams.values(): stream["status"] = "completed"
    except (Exception, KeyboardInterrupt) as error:
        failure = str(error)
        for stream in streams.values(): stream["status"] = "incomplete"; stream["failure"] = failure
    finally:
        if native and native.poll() is None:
            native.terminate()
            try: native.wait(timeout=5)
            except subprocess.TimeoutExpired: native.kill(); native.wait()
        if channel: channel.close()
        for name, stream in streams.items():
            (output/name/"events.jsonl").write_bytes(b"".join(events))
            (output/name/"run.json").write_text(json.dumps(stream, indent=2)+"\n")
    result = analyze_pair(output)
    (output/"summary.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))
    if failure: print(failure)
    return 0 if result["observation"] == "no-outbound-packets-in-observed-windows" else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--acknowledge-isolated-host", action="store_true")
    args = parser.parse_args()
    if not args.acknowledge_isolated_host: parser.error("--acknowledge-isolated-host is required for all-process capture")
    raise SystemExit(run_pair(args.probe, args.output, args.acknowledge_isolated_host))
