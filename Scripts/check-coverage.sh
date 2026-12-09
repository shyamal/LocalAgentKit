#!/usr/bin/env bash
# Enforces the 80% line-coverage gate (metric M4) on LocalAgentKitCore and
# LocalAgentKitRuntime ONLY — see PLANNING.md §3.5, task M0-15. Other targets
# are not gated here.
#
# Runs the full suite and enforces the threshold independently for both modules.
# Missing/empty/malformed gated coverage is a failure, not a placeholder skip.
# Optional COVERAGE_REPORT_PATH writes fresh JSON; existing reports are rejected.
set -euo pipefail

cd "$(dirname "$0")/.."

THRESHOLD="${COVERAGE_THRESHOLD:-80}"

swift test --enable-code-coverage

BIN_PATH="$(swift build --show-bin-path)"
PROFDATA="$BIN_PATH/codecov/default.profdata"

# SwiftPM supports both a combined package bundle and per-target test bundles.
shopt -s nullglob
BINARIES=("$BIN_PATH"/*.xctest/Contents/MacOS/*)
if [ ${#BINARIES[@]} -eq 0 ] || [ ! -f "$PROFDATA" ]; then
    echo "Coverage artifacts not found under $BIN_PATH." >&2
    exit 1
fi
EXPORT_ARGS=("${BINARIES[0]}")
for binary in "${BINARIES[@]:1}"; do
    EXPORT_ARGS+=(-object "$binary")
done
LCOV_FILE="$(mktemp)"
trap 'rm -f "$LCOV_FILE"' EXIT
xcrun llvm-cov export -format=lcov -instr-profile="$PROFDATA" \
    "${EXPORT_ARGS[@]}" > "$LCOV_FILE"

REPORT_ARGS=("$LCOV_FILE" --threshold "$THRESHOLD")
if [ -n "${COVERAGE_REPORT_PATH:-}" ]; then
    REPORT_ARGS+=(--report "$COVERAGE_REPORT_PATH")
fi
RESULT_STATUS=0
python3 Scripts/coverage_report.py "${REPORT_ARGS[@]}" || RESULT_STATUS=$?
# Only expose a freshly generated valid report, including a legitimate below-floor result.
# Parse/I/O failures (exit 2) must not publish a stale or partial report.
if [ "$RESULT_STATUS" -le 1 ] && [ -n "${COVERAGE_REPORT_PATH:-}" ] && [ -n "${GITHUB_OUTPUT:-}" ]; then
    printf 'report_path=%s\n' "$COVERAGE_REPORT_PATH" >> "$GITHUB_OUTPUT"
fi
exit "$RESULT_STATUS"
