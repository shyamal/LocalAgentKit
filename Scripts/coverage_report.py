#!/usr/bin/env python3
"""Fail-closed, per-module Core/Runtime line coverage from llvm-cov LCOV export."""
import argparse
import json
import math
from pathlib import Path
import re
import sys

MODULES = ("LocalAgentKitCore", "LocalAgentKitRuntime")
ROOT = Path(__file__).resolve().parents[1]


def threshold_value(value):
    try:
        result = float(value)
    except (ValueError, TypeError) as error:
        raise ValueError("threshold must be a finite number from 0 through 100") from error
    if not math.isfinite(result) or not 0 <= result <= 100:
        raise ValueError("threshold must be a finite number from 0 through 100")
    return result


def analyze(text, source_root=ROOT, threshold=80):
    threshold = threshold_value(threshold)
    root = Path(source_root).resolve()
    covered = {name: {} for name in MODULES}
    current = None
    for record in text.splitlines():
        if record.startswith("SF:"):
            path = Path(record[3:])
            path = (path if path.is_absolute() else root/path).resolve()
            current = None
            try:
                relative = path.relative_to(root)
            except ValueError:
                continue
            parts = relative.parts
            if len(parts) >= 3 and parts[0] == "Sources" and parts[1] in MODULES:
                if not path.is_file() or path.suffix != ".swift":
                    raise ValueError("gated source is missing or not a Swift file: " + str(relative))
                current = parts[1], path
        elif record == "end_of_record":
            current = None
        elif record.startswith("DA:") and current:
            fields = record[3:].split(",")
            if len(fields) not in (2, 3) or not all(re.fullmatch(r"[0-9]+", field) for field in fields[:2]):
                raise ValueError("malformed gated line coverage record")
            line, hits = map(int, fields[:2])
            if line <= 0:
                raise ValueError("source line number must be positive")
            module, path = current
            key = str(path), line
            covered[module][key] = covered[module].get(key, False) or hits > 0
    modules = {}
    for module, lines in covered.items():
        if not lines:
            raise ValueError("missing or empty coverage for " + module)
        hit, total = sum(lines.values()), len(lines)
        modules[module] = {"coveredLines": hit, "coverableLines": total,
            "percentage": 100*hit/total, "passed": 100*hit >= threshold*total}
    hit = sum(item["coveredLines"] for item in modules.values())
    total = sum(item["coverableLines"] for item in modules.values())
    return {"schemaVersion": 1, "threshold": threshold, "modules": modules,
        "combined": {"coveredLines": hit, "coverableLines": total, "percentage": 100*hit/total},
        "passed": all(item["passed"] for item in modules.values()),
        "scope": "root SDK tests; source lines unioned across test bundles; each gated module must meet threshold"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lcov")
    parser.add_argument("--source-root", default=str(ROOT))
    parser.add_argument("--threshold", default="80")
    parser.add_argument("--report", help="Fresh JSON path; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        result = analyze(Path(args.lcov).read_text(), args.source_root, args.threshold)
        if args.report:
            with Path(args.report).open("x") as output:
                json.dump(result, output, indent=2, allow_nan=False)
                output.write("\n")
    except (ValueError, OSError) as error:
        print("Coverage evidence error: " + str(error), file=sys.stderr)
        return 2
    for module, item in result["modules"].items():
        print(f'{module}: {item["percentage"]:.2f}% ({item["coveredLines"]}/{item["coverableLines"]} lines)')
    item = result["combined"]
    print(f'LocalAgentKitCore + LocalAgentKitRuntime line coverage: {item["percentage"]:.2f}% ({item["coveredLines"]}/{item["coverableLines"]} lines)')
    print(("PASS" if result["passed"] else "FAIL") + f': each gated module must meet {result["threshold"]:g}%')
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
