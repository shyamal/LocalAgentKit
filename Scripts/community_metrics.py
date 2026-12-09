#!/usr/bin/env python3
"""Report reviewed M13 ledger observations offline; never infer a community census."""
import argparse
import calendar
from datetime import date
import hashlib
import json
from pathlib import Path
import re

REPOSITORY = "shyamal/LocalAgentKit"
PR = re.compile(r"https://github\.com/shyamal/LocalAgentKit/pull/[1-9][0-9]*(?:#[A-Za-z0-9_-]+)?")
RELEASE = re.compile(r"https://github\.com/shyamal/LocalAgentKit/releases/tag/[A-Za-z0-9_.-]+")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(value)


def window_end(start):
    month = start.month - 1 + 6
    year, month = start.year + month // 12, month % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def analyze(ledger, as_of):
    as_of = day(as_of)
    if not isinstance(ledger, dict) or type(ledger.get("schemaVersion")) is not int or ledger["schemaVersion"] != 1:
        raise ValueError("unsupported ledger schema")
    if ledger.get("repository") != REPOSITORY:
        raise ValueError("unexpected repository")
    if not {"launch", "reviewedThrough", "contributions"}.issubset(ledger):
        raise ValueError("incomplete ledger")
    launch = ledger["launch"]
    start = end = None
    if launch is not None:
        if not isinstance(launch, dict) or not RELEASE.fullmatch(str(launch.get("evidence", ""))):
            raise ValueError("launch requires a public release evidence link")
        start = day(launch.get("date"))
        end = window_end(start)
    reviewed = ledger["reviewedThrough"]
    if reviewed is not None:
        reviewed = day(reviewed)
        if reviewed > as_of:
            raise ValueError("review date exceeds report date")
    entries = ledger["contributions"]
    if not isinstance(entries, list):
        raise ValueError("contributions must be a list")
    identifiers, counted, exclusions = set(), [], []
    counts = {"tools": 0, "modelProviders": 0}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid contribution")
        identifier = entry.get("id")
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,159}", identifier):
            raise ValueError("invalid capability identity")
        if identifier in identifiers:
            raise ValueError("duplicate capability identity: " + identifier)
        identifiers.add(identifier)
        if entry.get("kind") not in ("tool", "model-provider", "other"):
            raise ValueError("unknown contribution kind")
        if entry.get("affiliation") not in ("community", "maintainer", "bot", "unknown"):
            raise ValueError("unknown affiliation")
        if not PR.fullmatch(str(entry.get("pullRequest", ""))):
            raise ValueError("contribution requires a repository PR evidence link")
        if type(entry.get("reviewed")) is not bool:
            raise ValueError("reviewed must be a boolean")
        if "mergedOn" not in entry:
            raise ValueError("missing merge date field")
        merged = day(entry["mergedOn"]) if entry["mergedOn"] is not None else None
        reasons = []
        if not entry["reviewed"]:
            reasons.append("pending-review")
        if entry["affiliation"] != "community":
            reasons.append("not-confirmed-community")
        if entry["kind"] == "other":
            reasons.append("outside-tool-model-provider-scope")
        if merged is None:
            reasons.append("not-merged")
        elif merged > as_of:
            reasons.append("after-report-date")
        if start is None or as_of < start:
            reasons.append("launch-window-not-started")
        elif merged is not None and not start <= merged < end:
            reasons.append("outside-launch-window")
        if reasons:
            exclusions.append({"id": identifier, "reasons": reasons})
        else:
            counted.append(identifier)
            counts["tools" if entry["kind"] == "tool" else "modelProviders"] += 1
    started = start is not None and as_of >= start
    return {
        "schemaVersion": 1, "metric": "M13", "asOf": as_of.isoformat(),
        "windowStatus": "not-started" if not started else ("complete" if as_of >= end else "in-progress"),
        "launchDate": start.isoformat() if start else None,
        "windowEndExclusive": end.isoformat() if end else None,
        "reviewedThrough": reviewed.isoformat() if reviewed else None,
        "observedCounts": {**counts, "total": sum(counts.values())} if started else None,
        "countedCapabilityIDs": counted, "excluded": exclusions,
        "censusVerified": False,
        "limits": [
            "Manual reviewed ledger observations, not an exhaustive GitHub or ecosystem census.",
            "Launch date, merge dates, affiliation and review status require human evidence review.",
            "Two quarters means six calendar months from recorded launch, with an exclusive end date.",
            "Capabilities count once; fixes, maintainers, bots, unknown authors and other provider types do not count.",
            "No launch means no measured post-launch count; an empty ledger is not zero adoption.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--as-of", required=True, help="YYYY-MM-DD, explicit observation date")
    parser.add_argument("--output", type=Path, help="Fresh optional report, never overwritten")
    args = parser.parse_args(argv)
    try:
        raw = args.ledger.read_bytes()
        report = analyze(json.loads(raw), args.as_of)
        report["ledgerSHA256"] = hashlib.sha256(raw).hexdigest()
        text = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.output:
            with args.output.open("x") as destination:
                destination.write(text)
        else:
            print(text, end="")
    except (OSError, ValueError, TypeError, OverflowError) as error:
        print("Community evidence error: " + str(error))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
