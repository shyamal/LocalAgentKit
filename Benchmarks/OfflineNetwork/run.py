#!/usr/bin/env python3
"""Run an unprivileged probe with explicitly scoped, bounded tcpdump captures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import time
import uuid

from analyze import APP_SCOPE, HOST_SCOPE, PHASES, capture_command, inspect


class Channel:
    def __init__(self, stream):
        self.stream = stream
        self.pending = b""
        self.selector = selectors.DefaultSelector()
        self.selector.register(stream, selectors.EVENT_READ)

    def line(self, timeout):
        deadline = time.monotonic()+timeout
        while b"\n" not in self.pending:
            remaining = deadline-time.monotonic()
            if remaining <= 0 or not self.selector.select(remaining): raise TimeoutError("native/capture watchdog expired")
            chunk = os.read(self.stream.fileno(), 4096)
            if not chunk: raise RuntimeError("native/capture exited before expected boundary")
            self.pending += chunk
            if b"\n" not in self.pending and len(self.pending) > 65536:
                raise ValueError("native/capture line exceeds 64 KiB")
        line, self.pending = self.pending.split(b"\n", 1)
        if len(line) > 65536: raise ValueError("native/capture line exceeds 64 KiB")
        return line+b"\n"

    def close(self): self.selector.close()


def stop_capture(capture):
    if capture.poll() is None:
        subprocess.run(["sudo", "-n", "/bin/kill", "-INT", str(capture.pid)], check=True)
    try: return capture.wait(timeout=10)
    except subprocess.TimeoutExpired:
        subprocess.run(["sudo", "-n", "/bin/kill", "-TERM", str(capture.pid)], check=True)
        capture.wait(timeout=5)
        raise RuntimeError("capture did not stop cleanly")


def run(probe, output, scope=APP_SCOPE, acknowledge_isolated_host=False):
    if scope not in (APP_SCOPE, HOST_SCOPE): raise ValueError("unknown capture scope")
    if scope == HOST_SCOPE and not acknowledge_isolated_host:
        raise ValueError("All-process capture requires --acknowledge-isolated-host in a dedicated synthetic test environment")
    if os.geteuid() == 0: raise ValueError("Run Python and the SDK as your normal user, never as root")
    probe = Path(probe).resolve(strict=True)
    output = Path(output)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    os.chmod(output, 0o700)
    run_id = str(uuid.uuid4()).upper()
    manifest = {"schemaVersion": 1, "runID": run_id, "status": "not_started",
        "scope": scope, "isolationAcknowledged": acknowledge_isolated_host if scope == HOST_SCOPE else False, "graceSeconds": 5,
        "phases": [], "captures": {}, "probeSHA256": hashlib.sha256(probe.read_bytes()).hexdigest()}
    native = None
    channel = None
    try:
        permission = subprocess.run(["sudo", "-n", "true"], capture_output=True)
        if permission.returncode: raise PermissionError("Packet capture needs administrator authorization. Run sudo -v yourself in Terminal, then run this script there without sudo.")
        with (output/"native.stderr").open("wb") as errors, (output/"events.jsonl").open("wb") as events:
            native = subprocess.Popen([str(probe), run_id], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
            channel = Channel(native.stdout)
            def event():
                line = channel.line(90)
                events.write(line); events.flush()
                result = json.loads(line)
                if result.get("runID") != run_id or result.get("pid") != native.pid: raise ValueError("native identity mismatch")
                return result
            if event().get("kind") != "ready": raise ValueError("probe not ready")
            manifest["pid"] = native.pid
            for phase in PHASES:
                command = capture_command(native.pid, scope)
                with (output/(phase+".stdout")).open("wb") as packets, (output/(phase+".stderr")).open("wb") as messages:
                    capture = subprocess.Popen(command, stdout=packets, stderr=subprocess.PIPE)
                    monitor = Channel(capture.stderr)
                    entry = {"command": command}
                    try:
                        while True:
                            line = monitor.line(10); messages.write(line); messages.flush()
                            if b"listening on pktap" in line: break
                        entry["readyWallSeconds"] = time.time()
                        native.stdin.write((phase+"\n").encode()); native.stdin.flush()
                        begin = event()
                        if (begin.get("kind"), begin.get("phase")) != ("phaseStarted", phase): raise ValueError("unexpected start")
                        end = event()
                        if (end.get("kind"), end.get("phase"), end.get("status")) != ("phaseEnded", phase, "completed"): raise ValueError("workload/control failed; no retries")
                        time.sleep(5 if phase == "workload" else .25)
                    finally:
                        entry["stopWallSeconds"] = time.time()
                        try: entry["exitCode"] = stop_capture(capture)
                        except Exception:
                            if capture.poll() is None: manifest["cleanupRequiredPID"] = capture.pid
                            raise
                        finally:
                            messages.write(monitor.pending); monitor.pending = b""
                            if capture.poll() is not None: messages.write(capture.stderr.read())
                            monitor.close(); capture.stderr.close()
                for suffix in ("stdout", "stderr"): entry[suffix+"SHA256"] = hashlib.sha256((output/(phase+"."+suffix)).read_bytes()).hexdigest()
                manifest["captures"][phase] = entry
                manifest["phases"].append(phase)
            native.stdin.write(b"finish\n"); native.stdin.flush()
            if event().get("kind") != "finished" or native.wait(timeout=5) != 0: raise ValueError("native completion missing")
            manifest["status"] = "completed"
    except (Exception, KeyboardInterrupt) as error:
        manifest["status"] = "incomplete"
        manifest["failure"] = str(error)
    finally:
        if native and native.poll() is None:
            native.terminate()
            try: native.wait(timeout=5)
            except subprocess.TimeoutExpired: native.kill(); native.wait()
        if channel: channel.close()
        (output/"run.json").write_text(json.dumps(manifest, indent=2)+"\n")
    result = inspect(output)
    (output/"summary.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))
    if manifest.get("failure"): print(manifest["failure"])
    return 0 if result["observation"] in ("no-app-process-packets-observed", "no-isolated-host-outbound-packets-observed") else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--scope", choices=["app", "isolated-host"], default="app")
    parser.add_argument("--acknowledge-isolated-host", action="store_true", help="Confirm a dedicated synthetic test environment; all-process metadata can include unrelated traffic")
    args = parser.parse_args()
    raise SystemExit(run(args.probe, args.output, HOST_SCOPE if args.scope == "isolated-host" else APP_SCOPE, args.acknowledge_isolated_host))
