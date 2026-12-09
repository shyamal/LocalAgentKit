# Sustained test coverage (M6-09)

The root SDK suite runs without a device or model assets. CI now requires **each**
of `LocalAgentKitCore` and `LocalAgentKitRuntime` to reach 80% line coverage on
every run. A high combined score cannot compensate for a failing module.

## Gate and retained evidence

Run from the repository root:

```bash
./Scripts/check-coverage.sh
# Optional fresh aggregate report; an existing output is an error:
COVERAGE_REPORT_PATH=/tmp/core-runtime-coverage-new.json ./Scripts/check-coverage.sh
```

The script runs the complete root Swift suite with instrumentation, exports LCOV
from all SwiftPM test bundles, and invokes `Scripts/coverage_report.py`. The parser
unions line hits by canonical source path and line number, including relative and
absolute aliases. Only sources under this checkout's two gated module directories
count. Missing/empty module coverage, nonexistent gated sources, malformed gated
line records, and nonfinite or out-of-range thresholds fail the gate. The comparison
uses unrounded percentages. This checks exported line evidence; it does not assert
that every possible source line or branch appears in LLVM's export.

`COVERAGE_THRESHOLD` supports local experiments from 0 through 100. CI explicitly
sets 80. CLI exit codes are 0 for pass, 1 for valid below-threshold evidence, and 2
for evidence or report I/O errors. Existing JSON files are never overwritten.

CI publishes only a freshly generated aggregate JSON report, including valid
below-threshold results, through the coverage step's output. Test/export/parser
failures do not publish a report path. The artifact contains module totals,
percentages, threshold and result, without source paths or raw profiles. It is
retained for 14 days using the repository's existing upload-artifact convention.
This provides per-run inspection, not a historical regression ratchet or permanent
benchmark archive. Hosted workflow execution remains to be observed after push.

## Local verification — 2026-12-09

Based on main `a395c69d7532895df3631db2579c9c01968133f2`, with no SDK source or
public API changes:

| Check | Observed result |
|---|---|
| Root instrumented Swift suite | 909 test functions passed across seven bundles |
| Core | 993/995 lines, 99.80% |
| Runtime | 2,943/2,988 lines, 98.49% |
| Combined, informational | 3,936/3,983 lines, 98.82% |
| Python automation suite | 150 tests passed, including nine coverage regressions |
| Socket-denied root suite | 909 test functions passed |
| Build, strict Swift format, layering, workflow lint | Passed; build warning-free |

The first local run measured 98.85% combined (Runtime 2,944/2,988); the final
wrapper/output check measured 98.82% (Runtime one covered line fewer), 0.03
percentage points below the preceding main check. SDK source is unchanged; the
run-to-run difference has not been attributed. Both modules pass independently. Regression fixtures
cover the combined-score false green, duplicate bundle hits, source aliases,
missing modules, invalid thresholds/line records, exact boundary comparisons,
failed-result reporting and refusal to overwrite stale reports.

## Boundaries

The 80% gate applies only to Core and Runtime; root tests also exercise other SDK
modules, but those modules have no coverage floor here. Standalone example/probe
packages have separate CI tests/builds and are not part of these coverage totals.
Native model quality, iPhone UI, battery, network capture, filesystem causality,
and independent security review need their own evidence. No native/device test or
Thread Sanitizer run is claimed for this tooling-only change. M6-06, M6-07 and
M6-08 remain open; this gate does not establish release readiness, M10 or M11.

## Integration check after main merge — 2026-12-09

Merged main `0828c8d` into the PR branch, retaining M6-08's in-progress task entry
and document-locality CI job alongside M6-09. The six standalone locality tests,
150 Python tests, workflow lint, shell syntax, locality Swift format, layering and
whitespace checks pass. The instrumented root suite again passes all 909 functions.
Coverage in this run is Core 993/995 (99.80%), Runtime 2,940/2,988 (98.39%),
combined 3,933/3,983 (98.74%). This is 0.08 percentage points below the preceding
PR run, in Runtime; no SDK source changed and the variation remains unattributed.
Both independent floors pass. Prior measurements above are retained as run-specific
evidence; this integration check does not extend the native/privacy claims.
