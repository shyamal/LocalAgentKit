# Harness evidence section for a release or OS update

Copy this into the proposed version's notes. Replace placeholders with retained
artifacts; write “unmeasured” when evidence is unavailable. Do not create a tag or
publish a release simply to fill this template.

## Identity and changes

- Proposed version/status, immutable candidate and preceding released source:
- Actual publication date (only after publication):
- API/default/platform changes, version impact and migration instructions:
- Model/planner/provider/source changes since the baseline:

## Measurements

For each suite, record raw report and provenance links, schema/suite/protocol
versions, source and executable hashes, OS/build, hardware, Xcode, model/asset
identity (or explicit unknown), repetitions, deadline, fixture clock and ordering.

| Suite and measured date | Baseline numerator/denominator | Candidate numerator/denominator | Comparison status and reasons | Consumer implication |
|---|---|---|---|---|
| Single-call schema validity | Unmeasured | Unmeasured | No baseline | Not goal completion |
| Multi-step goals and grounded tool calls, per planner | Unmeasured | Unmeasured | No baseline | Fixture versus real-tool scope |
| Refusals and expected-output matches | Unmeasured | Unmeasured | No baseline | Review status and fallback |
| Context budget/overflow and retained-source recall | Unmeasured | Unmeasured | No baseline | Recall method and limitations |

Retain no-call, text-only, refusal, timeout, extra-call and invalid results in the
correct denominators. An undefined rate is not 100%. Label synthetic evidence
separately. Include gate verdicts and missing coverage, not just headline rates.

## Compare safely

The existing offline comparator can check supported saved reports:

```bash
swift run LocalAgentKitEval compare --baseline /tmp/baseline.json \
  --candidate /tmp/candidate.json --output /tmp/comparison.json
```

Do not assume compatible report protocols prove causal OS attribution. Inspect
status, reasons and warnings; disclose legacy/provisional evidence. Protocol,
trial-set, planner, source, hardware and model-asset differences must remain
visible. A self-comparison can test tooling but is not a new OS drift result.
No baseline or incompatible inputs means no qualified delta. Do not manufacture
one by pooling planners, excluding failures or silently changing a suite.

## Decision, risks and publication

- Default/promotion decision and evidence supporting it:
- Observed regressions, unresolved reviews, missing tests and fallbacks:
- Security/offline/locality and independent-review gates still open:
- Hosted runner/deployment status and next measurement needed:

Link the [release checklist](release-checklist.md) and preserve older notes and
raw artifacts. Repository review notes are distinct from a published package
release. A successful CI smoke run is not native acceptance or release approval.
