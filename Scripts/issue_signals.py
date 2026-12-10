#!/usr/bin/env python3
"""Offline M14 observations from a reviewed ledger; no issue scraping or telemetry."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re

CATEGORIES = ("guardrail-refusal", "context-limit")
SOURCE = re.compile(r"https://github\.com/shyamal/LocalAgentKit/(?:issues|discussions)/[1-9][0-9]*")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("dates must be YYYY-MM-DD")
    return date.fromisoformat(value)


def analyze(ledger, since, until):
    start, end = day(since), day(until)
    if start >= end:
        raise ValueError("window must have a positive half-open date interval")
    if not isinstance(ledger, dict) or type(ledger.get("schemaVersion")) is not int or ledger["schemaVersion"] != 1:
        raise ValueError("unsupported ledger schema")
    if ledger.get("repository") != "shyamal/LocalAgentKit":
        raise ValueError("unexpected repository")
    if "reviewedThrough" not in ledger or not isinstance(ledger.get("threads"), list):
        raise ValueError("missing review metadata or thread list")
    reviewed_through = ledger["reviewedThrough"]
    if reviewed_through is not None:
        reviewed_through = day(reviewed_through).isoformat()
    entries = {}
    for entry in ledger["threads"]:
        if not isinstance(entry, dict) or not SOURCE.fullmatch(str(entry.get("source", ""))):
            raise ValueError("thread requires a canonical repository issue/discussion URL")
        source = entry["source"]
        if source in entries:
            raise ValueError("duplicate source URL")
        created = day(entry.get("createdOn"))
        reviewed = entry.get("reviewedOn")
        if "reviewedOn" not in entry or (reviewed is not None and day(reviewed) < created):
            raise ValueError("invalid review date")
        if entry.get("state") not in ("open", "closed", "unknown"):
            raise ValueError("unknown thread state")
        categories = entry.get("categories")
        if (not isinstance(categories, list) or any(item not in CATEGORIES for item in categories)
                or len(categories) != len(set(categories))):
            raise ValueError("invalid or repeated categories")
        if "duplicateOf" not in entry:
            raise ValueError("missing duplicate metadata")
        parent = entry["duplicateOf"]
        if parent is not None and not SOURCE.fullmatch(str(parent)):
            raise ValueError("invalid duplicate target")
        entries[source] = entry
    for source in entries:
        seen, cursor = set(), source
        while cursor is not None:
            if cursor in seen:
                raise ValueError("duplicate relationship cycle")
            if cursor not in entries:
                raise ValueError("duplicate target must be present in ledger")
            seen.add(cursor)
            cursor = entries[cursor]["duplicateOf"]
    counts = {category: 0 for category in CATEGORIES}
    nonduplicates = dict(counts)
    selected, excluded, states = [], [], {"open": 0, "closed": 0, "unknown": 0}
    pending = 0
    for source, entry in entries.items():
        if not start <= day(entry["createdOn"]) < end:
            continue
        if entry["reviewedOn"] is None:
            pending += 1
            excluded.append({"source": source, "reason": "pending-review"})
            continue
        if not entry["categories"]:
            excluded.append({"source": source, "reason": "reviewed-outside-signal-scope"})
            continue
        selected.append(source)
        states[entry["state"]] += 1
        for category in entry["categories"]:
            counts[category] += 1
            if entry["duplicateOf"] is None:
                nonduplicates[category] += 1
    return {
        "schemaVersion": 1, "metric": "M14", "sinceInclusive": since, "untilExclusive": until,
        "reviewedThrough": reviewed_through,
        "reviewCoverage": "unrecorded" if reviewed_through is None else "maintainer-declared; not verified",
        "observedThreadCount": len(selected), "observedCategoryCounts": counts,
        "nonDuplicateCategoryCounts": nonduplicates, "currentRecordedStates": states,
        "pendingReviewCount": pending, "countedSources": selected, "excluded": excluded,
        "populationVolume": None, "censusVerified": False,
        "limits": [
            "Counts reviewed recorded threads opened in this window, not runtime failures or affected users.",
            "Duplicate threads remain in raw volume; nonduplicate counts are not verified unique incidents.",
            "Categories overlap; summing category counts can double-count a thread.",
            "State/review fields are current ledger snapshots, not historical state at window end.",
            "No baseline, usage denominator, prevalence rate, automatic threshold or causal OS conclusion.",
            "No records or review coverage does not prove zero issue volume.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--since", required=True)
    parser.add_argument("--until", required=True, help="Exclusive ISO date; use equal-length windows for descriptive trends")
    parser.add_argument("--output", type=Path, help="Fresh optional JSON file, never overwritten")
    args = parser.parse_args(argv)
    try:
        raw = args.ledger.read_bytes()
        report = analyze(json.loads(raw), args.since, args.until)
        report["ledgerSHA256"] = hashlib.sha256(raw).hexdigest()
        text = json.dumps(report, indent=2, allow_nan=False) + "\n"
        if args.output:
            with args.output.open("x") as destination:
                destination.write(text)
        else:
            print(text, end="")
    except (OSError, ValueError, TypeError) as error:
        print("Issue evidence error: " + str(error))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
