#!/usr/bin/env python3
"""Summarize primary-PID metadata without exporting addresses or application labels."""
import argparse
import json
from pathlib import Path
import re

from analyze import HOST_SCOPE, inspect

# Process labels can contain spaces and parentheses, including truncated parentheses.
OWNER = re.compile(r"^\d+\.\d+\s+\([^,\n]+, proc (.*?):(-?\d+)(?=, (?:eproc |out\)))")


def primary_pid_counts(text, probe_pid):
    result = {"probePrimaryPIDPackets": 0, "otherPrimaryPIDPackets": 0, "unparsedOrUnknownPrimaryPIDLines": 0}
    for line in text.splitlines():
        if not line.strip(): continue
        match = OWNER.match(line)
        if not match or int(match[2]) <= 0:
            result["unparsedOrUnknownPrimaryPIDLines"] += 1
        elif int(match[2]) == probe_pid:
            result["probePrimaryPIDPackets"] += 1
        else:
            result["otherPrimaryPIDPackets"] += 1
    return result


def summarize(folder, expected_run_id):
    folder = Path(folder)
    observation = inspect(folder)
    if observation["runID"] != expected_run_id: raise ValueError("unexpected run identity")
    if observation["captureScope"] != HOST_SCOPE or observation["inconclusiveReasons"]:
        raise ValueError("attribution requires a validated isolated-host trace")
    run = json.loads((folder/"run.json").read_text())
    counts = primary_pid_counts((folder/"workload.stdout").read_text(), run["pid"])
    captured = observation["outboundPacketCounts"]["workload"]
    return {"schemaVersion": 1, "runID": observation["runID"], "captureScope": HOST_SCOPE,
        "observation": observation["observation"], "workloadOutboundPackets": captured,
        "workloadMetadataFilteredPackets": observation["metadataFilteredPacketCounts"]["workload"],
        "primaryPIDCounts": counts,
        "primaryPIDMetadataFullyParsed": counts["unparsedOrUnknownPrimaryPIDLines"] == 0 and sum(counts.values()) == captured,
        "SDKCausalityEstablished": False, "M10Verified": False,
        "limits": ["Primary PID is printed packet metadata, not effective/responsible-process attribution or executable identity attestation.",
                   "Other primary PIDs can include delegated SDK work; they are not automatically unrelated traffic.",
                   "Filtered packets are outside the capture selection and are not attributed by this summary.",
                   "Raw host traces remain private; this summary contains no process labels or network endpoints."]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--expected-run-id", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = summarize(args.folder, args.expected_run_id)
    with Path(args.output).open("x") as file:
        json.dump(result, file, indent=2); file.write("\n")
    print(json.dumps(result, indent=2))
