#!/usr/bin/env python3
"""Validate full-session resource evidence; never infer energy from battery percentages."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import uuid

PHASES = ["idle", "agent1", "agent2", "agent3"]


def number(value, lower=0, upper=float("inf")):
    return type(value) in (int, float) and math.isfinite(value) and lower <= value <= upper


def inspect(workload, report, expected_run_id):
    expected = str(uuid.UUID(expected_run_id)).upper()
    protocol = json.loads(Path(workload).read_text())
    if (type(protocol.get("version")) is not int or protocol["version"] not in (1, 2)
            or protocol.get("phases") != PHASES or protocol.get("batterySecondsPerPhase") != 300
            or protocol.get("sampleSeconds") != 1 or protocol.get("sessionPauseSeconds") != 1):
        raise ValueError("unknown workload protocol")
    if protocol["version"] == 2 and protocol.get("diagnosticSecondsPerPhase") != 60:
        raise ValueError("unknown diagnostic duration")
    events = [json.loads(line) for line in Path(report).read_text().splitlines()]
    if any(not isinstance(event, dict) for event in events):
        raise ValueError("events must be objects")
    if not events or events[0].get("kind") != "started":
        raise ValueError("missing header")
    meta = events[0].get("metadata", {})
    if not isinstance(meta, dict):
        raise ValueError("invalid metadata")
    if meta.get("workloadSHA256") != hashlib.sha256(Path(workload).read_bytes()).hexdigest():
        raise ValueError("workload hash mismatch")
    allowed_seconds = ("15", "60", "300") if protocol["version"] == 2 else ("15", "300")
    if meta.get("secondsPerPhase") not in allowed_seconds or meta.get("intervalSeconds") != "1":
        raise ValueError("unknown plan")
    active = None
    starts, ends, snapshots, sessions = {}, {}, {}, {}
    previous = -1
    terminal = None
    for index, event in enumerate(events):
        if terminal:
            raise ValueError("data after terminal event")
        if type(event.get("schemaVersion")) is not int or event["schemaVersion"] != 1 or event.get("runID") != expected or type(event.get("sequence")) is not int or event["sequence"] != index:
            raise ValueError("run identity or sequence mismatch")
        elapsed = event.get("elapsedSeconds")
        if not number(elapsed) or elapsed < previous:
            raise ValueError("invalid clock")
        previous = elapsed
        kind, phase = event.get("kind"), event.get("phase")
        if kind == "started":
            if index != 0:
                raise ValueError("duplicate header")
        elif kind == "phaseStarted":
            if active or len(starts) >= 4 or phase != PHASES[len(starts)]:
                raise ValueError("invalid phase order")
            active = phase
            starts[phase] = elapsed
            snapshots[phase], sessions[phase] = [], []
        elif kind in ("sample", "session", "phaseEnded"):
            if active != phase or phase is None:
                raise ValueError("event outside active phase")
            if kind == "phaseEnded":
                ends[phase] = elapsed
                active = None
            if kind == "session":
                metrics = event.get("session", {})
                if not isinstance(metrics, dict):
                    raise ValueError("invalid session")
                valid_counts = all(
                    type(metrics.get(key)) is int and metrics[key] == expected
                    for key, expected in {"turns": 4, "tools": 3, "approvals": 1}.items()
                )
                valid_model_calls = type(metrics.get("modelCalls")) is int and metrics["modelCalls"] >= 5
                valid_content = all(metrics.get(key) is True for key in ("retrieved", "checklist", "saved"))
                if (phase == "idle" or not valid_counts or not valid_model_calls
                        or not valid_content or not number(event.get("latencySeconds"))):
                    raise ValueError("invalid session evidence")
                sessions[phase].append(event)
        elif kind in ("finished", "cancelled", "interrupted"):
            terminal = kind
            if kind == "finished" and (active or list(ends) != PHASES or any(not sessions[p] for p in PHASES[1:])):
                raise ValueError("premature finish")
        else:
            raise ValueError("unknown event")
        if kind in ("sample", "phaseStarted", "phaseEnded"):
            snap = event.get("snapshot", {})
            if not isinstance(snap, dict):
                raise ValueError("invalid snapshot")
            if snap.get("thermal") not in ("nominal", "fair", "serious", "critical", "unknown") or snap.get("batteryState") not in ("unplugged", "full", "charging", "unknown"):
                raise ValueError("invalid snapshot state")
            if type(snap.get("foreground")) is not bool or type(snap.get("lowPowerMode")) is not bool:
                raise ValueError("invalid snapshot flags")
            for key in ("batteryLevel", "brightness"):
                if snap.get(key) is not None and not number(snap[key], 0, 1):
                    raise ValueError("invalid snapshot reading")
            if snap.get("footprintBytes") is not None and (type(snap["footprintBytes"]) is not int or snap["footprintBytes"] < 0):
                raise ValueError("invalid footprint")
            snapshots[phase].append((elapsed, snap))
    reasons = []
    if terminal != "finished": reasons.append("incomplete run")
    if meta.get("configuration") != "Release": reasons.append("not Release")
    if meta.get("secondsPerPhase") != "300": reasons.append("short smoke protocol")
    flat = [s for phase in snapshots.values() for _, s in phase]
    if not flat or any(s["batteryState"] != "unplugged" or s.get("batteryLevel") is None for s in flat): reasons.append("not continuously known unplugged")
    if any(not s["foreground"] or s["thermal"] not in ("nominal", "fair", "serious") for s in flat): reasons.append("foreground or thermal interruption")
    if any(s.get("brightness") is None for s in flat) or (flat and max(s.get("brightness") or 0 for s in flat) - min(s.get("brightness") or 0 for s in flat) > .01): reasons.append("brightness unknown or changed")
    if len({s["lowPowerMode"] for s in flat}) != 1: reasons.append("low power mode changed")
    levels = [s["batteryLevel"] for s in flat if s.get("batteryLevel") is not None]
    if any(b > a + 1e-6 for a, b in zip(levels, levels[1:])): reasons.append("battery level increased")
    for phase in PHASES:
        readings = snapshots.get(phase, [])
        if phase not in ends or phase not in starts or ends[phase] - starts[phase] < 300: reasons.append(f"{phase}: insufficient duration")
        if len(readings) < 2 or any(b[0]-a[0] > 5 for a,b in zip(readings, readings[1:])): reasons.append(f"{phase}: sampling gap")
    eligible = not reasons
    phase_results = {}
    for phase, readings in snapshots.items():
        footprints = [s["footprintBytes"] for _,s in readings if s.get("footprintBytes") is not None]
        phase_results[phase] = {"sessions": len(sessions[phase]), "seconds": ends.get(phase, previous) - starts[phase],
            "peakCallerFootprintBytes": max(footprints, default=None),
            "thermalStates": sorted({s["thermal"] for _,s in readings})}
        if eligible:
            phase_results[phase]["observedBatteryPercentagePointDrop"] = 100 * (readings[0][1]["batteryLevel"] - readings[-1][1]["batteryLevel"])
    failure = events[-1].get("metadata", {}) if terminal in ("interrupted", "cancelled") else {}
    return {"runID": expected, "complete": terminal == "finished", "batteryEligible": eligible,
        "failureTurn": failure.get("failedTurn"), "failureCategory": failure.get("failureCategory"),
        "ineligibleReasons": reasons, "phases": phase_results,
        "limits": "Single observational run; coarse battery readings are not energy. Caller footprint excludes model services. Idle is context, not a causal subtraction. No hourly extrapolation or unload claim."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload"); parser.add_argument("report"); parser.add_argument("output")
    parser.add_argument("--expected-run-id", required=True)
    args = parser.parse_args()
    try:
        result = inspect(args.workload, args.report, args.expected_run_id)
    except (ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
