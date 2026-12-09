# Harness release notes (M6-13)

## Published for repository review

`RELEASE_NOTES.md` provides an explicitly unreleased native-behavior snapshot,
linked from the main README and evaluation guide. It reports the retained
November Mac/iPhone planner and single-tool results alongside older refusal and
context-load evidence, with denominators, protocol/provenance links, failures,
limitations and consumer implications. No package tag or hosted GitHub Release
is created. The release checklist links a reusable evidence template for later
versioned releases and OS updates.

The Mac/phone observations are not a controlled OS upgrade comparison. Different
hardware/OS, ordering, source/provider history and unpinned system-model assets
remain visible. No numerical causal OS delta is published. Historical refusal and
context measurements are not relabelled as fresh OS 27 results. Synthetic evidence
is excluded from native-quality tables. The state-machine default and model-driven
no-go decision remain unchanged.

## Local verification — 2026-12-09

Based on main `6f41c0e` (M6-12 merged):

- Rechecked six November planning/probe reports for native status, protocol metadata
  and displayed numerators; all 16 retained artifact hashes match the two original
  manifests plus the three linked historical reports. The historical schema-valid,
  refusal/expected-output and context counts match the note's numbers.
- Existing independent raw-result replay passes for both hosts, and report-comparison
  tests pass: 11 functions in two suites, including the parameterized two-host replay.
- All 154 Python automation tests pass.
- All 54 local targets linked from the notes/template/checklist/evaluation guide/root
  README exist; diff whitespace checks pass.
- The [evidence-check record](release-notes-evidence-2026-12-09.json) retains paths
  and SHA-256 values. It is a maintainer check, not a signed independent attestation.

Reproduce the existing independent replay and automation tests:

```bash
swift test --filter 'RetainedPlannerEvidenceTests|ReportComparisonTests'
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
```

No raw native artifact was modified or regenerated. There is no fresh native run,
OS beta installation, runner registration/activation, hardware attribution test,
full SDK suite, coverage, DocC/API-freeze rerun or release publication. This is a
Markdown/retained-evidence change with no SDK/API/CLI/default changes. Hosted CI
and a qualified stable/beta drift series remain pending (M1-EV-07); independent
security, traffic/delegation and full document-locality gates remain open.
