# Refusal/context issue tracking (M6-16)

## Implemented

The M14 reviewed ledger, offline stdlib-Python reporter, minimal behavior-report
issue template and contributor policy support triage of guardrail-refusal and
context-limit issue/question signals. Scope is public repository issues and
available discussions; no scrape, automatic label/settings changes, telemetry or
external messages are performed.

Reports select creation dates in an explicit half-open interval. Reviewed raw
thread volume retains duplicate and closed threads; categories can overlap.
Nonduplicate counts are separately labelled and not claimed to be unique incidents.
Pending and reviewed-out-of-scope records remain visible. Canonical source URLs,
review chronology, duplicate IDs/relationships and schema are validated; cycles
and dangling duplicate targets fail closed. Current state/review snapshots do not
claim historical status at the window end.

The live ledger is empty and has no declared review cutoff. Current CLI output
records zero observed ledger threads, unrecorded review coverage, unknown
population volume and censusVerified false. It never claims zero user reports,
zero runtime failures, a healthy OS, adoption prevalence or statistical significance.

## Verification — 2026-12-10

Based on main `b8df41f` (M6-15 merged):

- Nine new Python tests cover the initial unknown-coverage ledger, category
  overlap, duplicate/raw/nonduplicate semantics, pending/out-of-scope/closed rows,
  creation-date boundaries, duplicate/dangling/cyclic sources, malformed evidence,
  discussion URLs/review metadata and report digest/no-overwrite behavior.
- All 179 Python automation tests pass. Existing CI discovers the added tests.
- Real-ledger CLI smoke for `[2026-12-01, 2026-12-10)` retains unknown-coverage and
  null population semantics. No issue records were fabricated to populate a chart.
- All 43 local link targets across README, CONTRIBUTING and tracking policy exist;
  whitespace checks pass.

```bash
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
python3 Scripts/issue_signals.py docs/adoption/issue-signals.json \
  --since 2026-12-01 --until 2026-12-10
```

The initial remote fetch/status check was slow, then completed. PR #112 was merged;
the feature branch is based on that current main before documentation integration.

## Limits

No historical GitHub census, real reporter intake, new issue/discussion creation,
reviewed user sample, usage denominator, automatic alert threshold or causal OS
comparison was performed. Classification/merge state and review scope remain
human evidence decisions; the helper does not verify remote facts. Report schema
1 contains only ledger references/metadata and a digest, not user transcripts.
No recorded issue report or support conversation is committed.

No SDK/API/default/dependency changes, native generation, full Swift suite,
coverage, API-freeze, DocC, device or Thread Sanitizer rerun is claimed for this
Python/data/Markdown change. Hosted CI and actual issue-template presentation
remain unobserved. This closes tracking instrumentation, not a support-volume
baseline or Milestone 6 release approval. Independent developer/security,
network/delegation and full document-locality gates remain open.
