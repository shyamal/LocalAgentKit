# Community tracking instrumentation (M6-15)

## Implemented

A reviewed local JSON ledger and stdlib-Python helper report M13 observations for
repository-merged community tools/model providers. The policy defines capability
identity, six-calendar-month launch window, affiliation/review exclusions and
provenance. Other provider types, fixes, bots, maintainers and unresolved work do
not inflate counts. The helper performs no GitHub scraping, telemetry or network
requests, and never infers a census from an empty ledger.

The initial ledger deliberately has no launch/review-through dates or rows.
The real-ledger report is `not-started`, `observedCounts: null` and
`censusVerified: false`. No historical PR inventory, external ecosystem review,
real adoption baseline or public launch is established by this task. A complete
window later means elapsed time, not complete evidence coverage.

## Verification — 2026-12-09

Based on main `45c85ec` (M6-14 merged):

- Nine new Python tests cover the real unlaunched ledger, multiple capabilities
  in one PR, maintainer/bot/unknown/pending/unmerged/out-of-scope exclusions,
  half-open/month-end-clamped windows, as-of/future dates, duplicate identities,
  invalid schema/repository/date/evidence, observed-zero-versus-census semantics
  and fresh-report hash/no-overwrite behavior.
- All 170 Python automation tests pass. Existing CI discovers the new tests.
- Real-ledger CLI smoke confirms not-started/null-count semantics, without
  synthesizing contribution records. Output remains local under `/tmp`.
- All 40 local link targets in README, CONTRIBUTING and the policy exist;
  whitespace checks pass.

```bash
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
python3 Scripts/community_metrics.py docs/adoption/community-contributions.json \
  --as-of 2026-12-09
```

Report schema 1 retains the ledger digest, explicit observation/window/review
dates, per-kind counts, capability IDs and exclusion reasons. Dates, publication,
merged status and affiliation remain human-reviewed declarations. Public PR
links constrain evidence shape; they are not fetched or independently attested.

## Limits

Tracking infrastructure is complete; first-two-quarter post-launch measurement
remains pending an actual reviewed launch date, contribution review and future
observations. The repository-only scope excludes external packages/forks, and
counts are never labelled the ecosystem total. No actual community count or
independent developer result is fabricated. No public label/repository settings
or external communication changed.

No SDK/API/default/dependency changes, native generation, full Swift suite,
coverage, API-freeze, DocC, device or Thread Sanitizer rerun is claimed for this
Python/data/documentation change. Hosted CI remains unobserved. Independent
security, traffic/delegation and full document-locality gates remain open.
