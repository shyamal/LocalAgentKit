#!/usr/bin/env python3
"""Conservative app-process packet observation, never whole-system M10 certification."""
import hashlib
import json
import math
from pathlib import Path
import re
import uuid

PHASES = ["before4", "before6", "workload", "after4", "after6"]
APP_SCOPE = "macos-pid-effective-pid-outbound-all-interfaces"
HOST_SCOPE = "macos-isolated-host-outbound-all-interfaces"


def capture_command(pid, scope):
    if scope not in (APP_SCOPE, HOST_SCOPE): raise ValueError("unknown capture scope")
    selection = f"(pid={pid} or epid={pid}) and dir=out" if scope == APP_SCOPE else "dir=out"
    return ["sudo", "-n", "/usr/sbin/tcpdump", "-i", "pktap,all", "-n", "-l", "-q", "-tt", "--immediate-mode", "-k", "NPDI", "-s", "256", "-Q", selection]


def has_control(text, phase, pid, boundaries):
    family, address = ("IP6", "::1") if phase.endswith("6") else ("IP", "127.0.0.1")
    pattern = (rf"(?m)^(\d+\.\d+) \(lo0, proc [^,():]+:{pid}, out\) "
               rf"{family} {re.escape(address)}\.\d+ > {re.escape(address)}\.9: UDP, length 11\s*$")
    return any(boundaries[0] <= float(timestamp) <= boundaries[1] for timestamp in re.findall(pattern, text))



def statistics(text):
    result = {}
    for key, phrase in [("captured", "captured"), ("kernelDrops", "dropped by kernel")]:
        values = re.findall(r"(?m)^(\d+) packets? " + phrase + r"\s*$", text)
        if len(values) != 1:
            raise ValueError("missing or ambiguous tcpdump statistics")
        result[key] = int(values[0])
    interface = re.findall(r"(?m)^(\d+) packets? dropped by interface\s*$", text)
    if len(interface) > 1:
        raise ValueError("ambiguous interface drop statistics")
    result["interfaceDrops"] = int(interface[0]) if interface else None
    metadata = re.findall(r"(?m)^(\d+) drops? by metadata filter\s*$", text)
    if len(metadata) > 1:
        raise ValueError("ambiguous metadata filter statistics")
    result["metadataFiltered"] = int(metadata[0]) if metadata else None
    return result


def inspect(folder):
    folder = Path(folder)
    run = json.loads((folder / "run.json").read_text())
    expected = str(uuid.UUID(run["runID"])).upper()
    reasons = []
    if type(run.get("schemaVersion")) is not int or run["schemaVersion"] != 1: reasons.append("unknown run schema")
    if run.get("status") != "completed": reasons.append("capture or workload incomplete")
    scope = run.get("scope")
    if scope not in (APP_SCOPE, HOST_SCOPE): reasons.append("unknown capture scope")
    if scope == HOST_SCOPE and run.get("isolationAcknowledged") is not True: reasons.append("isolated-host acknowledgment missing")
    pid = run.get("pid")
    if type(pid) is not int or pid <= 0: reasons.append("missing process identity")
    if run.get("graceSeconds") != 5: reasons.append("unknown tail window")
    if run.get("phases") != PHASES: reasons.append("missing or reordered capture phases")
    events = []
    event_path = folder / "events.jsonl"
    if event_path.exists():
        try:
            events = [json.loads(line) for line in event_path.read_text().splitlines()]
            if any(not isinstance(event, dict) for event in events):
                raise ValueError("native event must be an object")
        except (OSError, ValueError):
            events = []
            reasons.append("native event log unreadable or malformed")
    kinds = [(e.get("kind"), e.get("phase")) for e in events]
    sequence = [("ready", None)]
    for phase in PHASES: sequence += [("phaseStarted", phase), ("phaseEnded", phase)]
    sequence += [("finished", None)]
    if kinds != sequence: reasons.append("native protocol incomplete or reordered")
    previous = None
    for event in events:
        if event.get("schemaVersion") != 1 or event.get("runID") != expected or event.get("pid") != pid:
            reasons.append("native identity mismatch"); break
        wall, uptime = event.get("wallSeconds"), event.get("uptimeSeconds")
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in (wall, uptime)):
            reasons.append("invalid native clock"); break
        if previous and (wall < previous[0] or uptime < previous[1] or abs((wall-previous[0])-(uptime-previous[1])) > .1):
            reasons.append("clock discontinuity"); break
        previous = wall, uptime
        if event.get("kind") == "phaseEnded" and event.get("status") != "completed": reasons.append("native operation failed")
        if event.get("phase") == "workload" and event.get("kind") == "phaseEnded" and event.get("turns") != 2: reasons.append("incomplete agent turns")
    counts = {}
    metadata_filtered = {}
    for phase in PHASES:
        entry = run.get("captures", {}).get(phase)
        if not entry:
            reasons.append(phase + ": capture missing"); continue
        try:
            for suffix in ("stderr", "stdout"):
                data = (folder / (phase + "." + suffix)).read_bytes()
                if hashlib.sha256(data).hexdigest() != entry[suffix + "SHA256"]: raise ValueError("trace hash mismatch")
            command = entry.get("command")
            expected_command = capture_command(pid, scope)
            if command != expected_command or entry.get("exitCode") != 0: raise ValueError("capture command or exit mismatch")
            stderr = (folder / (phase + ".stderr")).read_text()
            if "listening on pktap" not in stderr: raise ValueError("capture readiness absent")
            stats = statistics(stderr)
            if stats["kernelDrops"] or stats["interfaceDrops"]: raise ValueError("capture packet loss")
            boundaries = [e["wallSeconds"] for e in events if e.get("phase") == phase]
            if any(type(entry.get(k)) not in (int, float) or not math.isfinite(entry[k]) for k in ("readyWallSeconds", "stopWallSeconds")): raise ValueError("invalid capture clock")
            if len(boundaries) != 2 or not (entry["readyWallSeconds"] <= boundaries[0] <= boundaries[1] <= entry["stopWallSeconds"]): raise ValueError("capture does not bracket operation")
            if phase == "workload" and entry["stopWallSeconds"]-boundaries[1] < 5: raise ValueError("tail window missing")
            text_present = bool((folder / (phase + ".stdout")).read_text().strip())
            if text_present != (stats["captured"] > 0): raise ValueError("packet transcript/statistics disagree")
            if phase != "workload" and not has_control((folder / (phase + ".stdout")).read_text(), phase, pid, boundaries): raise ValueError("probe IPv4/IPv6 control packet not identified")
            counts[phase] = stats["captured"]
            metadata_filtered[phase] = stats["metadataFiltered"]
        except (OSError, KeyError, TypeError, ValueError) as error:
            reasons.append(phase + ": " + str(error))
    if any(counts.get(p, 0) == 0 for p in PHASES if p != "workload"):
        reasons.append("IPv4/IPv6 before/after positive controls not all observed")
    subject = "app-process" if scope == APP_SCOPE else "isolated-host-outbound"
    observation = "inconclusive" if reasons else (f"no-{subject}-packets-observed" if counts.get("workload") == 0 else f"{subject}-packets-observed")
    scope_limit = ("Process/effective-process metadata filter only; OS-service traffic without matching attribution is excluded and delegated coverage is unproven." if scope == APP_SCOPE else "All-process outbound capture includes OS services but also unrelated traffic; isolation is caller-declared, and observed packets are not automatically SDK-attributed.")
    return {"runID": expected, "captureScope": scope, "observation": observation, "outboundPacketCounts": counts, "metadataFilteredPacketCounts": metadata_filtered,
            "inconclusiveReasons": reasons, "M10Verified": False,
            "limits": [scope_limit, "Counts are packets, not HTTP requests. No-traffic observation is limited to this workload and window.", "No iPhone/RVI, speech, vision, file-provider, custom-provider or whole-system verification.", "Full M6-07 remains open even if the scoped app-process observation succeeds."]}
