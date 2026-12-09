#!/usr/bin/env python3
"""Opt-in local onboarding feedback; never uploads data or runs setup commands."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
import uuid


def utc(nanoseconds):
    return datetime.fromtimestamp(nanoseconds / 1_000_000_000, timezone.utc).isoformat()


def make_report(metadata, start_wall, end_wall, start_monotonic, end_monotonic, outcome):
    if outcome not in ("success", "incomplete", "interrupted"):
        raise ValueError("unsupported outcome")
    clocks = (start_wall, end_wall, start_monotonic, end_monotonic)
    if any(type(value) is not int or value < 0 for value in clocks):
        raise ValueError("clock samples must be nonnegative integer nanoseconds")
    wall = (end_wall - start_wall) / 1_000_000_000
    monotonic = (end_monotonic - start_monotonic) / 1_000_000_000
    consistent = wall >= 0 and monotonic >= 0 and abs(wall - monotonic) <= 5
    eligible = outcome == "success" and metadata["freshProjectReported"] and consistent
    return {
        "schemaVersion": 1, "metric": "M12", "sessionID": str(uuid.uuid4()),
        "metadata": metadata, "startedAt": utc(start_wall), "finishedAt": utc(end_wall),
        "outcome": outcome, "elapsedWallSeconds": wall,
        "elapsedMonotonicSeconds": monotonic, "clockConsistent": consistent,
        "eligibleReportedM12Sample": eligible,
        "evidenceKind": "participant-reported; not independently verified",
        "limits": [
            "Start/finish and successful AgentRuntime.run return are participant observations.",
            "Includes builds, dependency resolution, assistance and response-to-timer delay; never paused.",
            "Scripted and native sessions must not be pooled; success is not native answer quality.",
            "Fresh-project, cache and familiarity declarations are not machine-attested.",
            "No independent developer gate, time target or adoption rate is certified.",
        ],
    }


def record(metadata, output, read=input, wall_clock=time.time_ns, monotonic_clock=time.monotonic_ns):
    # Reserve a fresh local file before timing; failures never replace an older report.
    with Path(output).open("x") as destination:
        read("Ready? Press Return immediately BEFORE git clone/package add in your other terminal. ")
        start_wall, start_monotonic = wall_clock(), monotonic_clock()
        print("Timer running. Include setup, builds, errors and assistance. Do not pause it.")
        print("After AgentRuntime.run returns successfully, type success; otherwise type incomplete.")
        try:
            while True:
                outcome = read("Outcome (success/incomplete): ").strip().lower()
                if outcome in ("success", "incomplete"):
                    break
                print("Use success only for a returned runtime run, not a build or final-looking text.")
        except (KeyboardInterrupt, EOFError):
            outcome = "interrupted"
        end_wall, end_monotonic = wall_clock(), monotonic_clock()
        report = make_report(metadata, start_wall, end_wall, start_monotonic, end_monotonic, outcome)
        json.dump(report, destination, indent=2, allow_nan=False)
        destination.write("\n")
    print(f'Local report: {output}; {report["elapsedWallSeconds"]:.2f}s; {outcome}')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Fresh local JSON file; never overwritten")
    parser.add_argument("--mode", required=True, choices=("scripted", "native"))
    parser.add_argument("--entry", required=True, choices=("clone", "package-add"))
    parser.add_argument("--project", required=True, choices=("fresh", "existing"))
    parser.add_argument("--familiarity", required=True, choices=("maintainer", "familiar", "unfamiliar"))
    parser.add_argument("--cache", required=True, choices=("cold", "warm", "unknown"))
    parser.add_argument("--sdk-revision", required=True, help="Reviewed source revision; no paths or personal details")
    args = parser.parse_args(argv)
    if not args.sdk_revision or len(args.sdk_revision) > 80 or not all(
        character.isalnum() or character in "-._/" for character in args.sdk_revision
    ):
        parser.error("sdk revision must be a short revision identifier")
    metadata = {
        "modelMode": args.mode, "entry": args.entry,
        "freshProjectReported": args.project == "fresh", "familiarityReported": args.familiarity,
        "cacheStateReported": args.cache, "sdkRevisionReported": args.sdk_revision,
    }
    try:
        report = record(metadata, args.output)
    except (OSError, ValueError, KeyboardInterrupt, EOFError) as error:
        print(f"No completed timing report: {error}")
        return 2
    return 0 if report["eligibleReportedM12Sample"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
