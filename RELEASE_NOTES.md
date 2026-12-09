# Release notes

## Unreleased — harness evidence snapshot (2026-12-09)

This is a repository review document, **not a published package release**. No tag,
GitHub Release or stable-version availability is implied. The API remains a frozen
1.0 candidate; outstanding security, network/locality and adoption gates remain
open. Measurements below are dated retained runs, not fresh tests of today's OS
or the current source revision.

### Agent behavior: keep the state-machine default

The latest retained planning protocol does **not** support promoting the
model-driven planner. It completed zero goals on both sampled hosts. The existing
state-machine open planner also falls below the grounded fixture-tool target;
keeping it as default is not a claim that open-ended planning is reliable.

| Measurement from 2026-11-21 | Mac / macOS 27.2.1 (26B131) | iPhone / iOS 27.2 (24B115) |
|---|---:|---:|
| Single-tool schema-valid first calls | 91/100 (91%) | 97/100 (97%) |
| Single-tool emitted calls that are schema-valid | 91/91 (100%) | 107/109 (98.17%) |
| Extra emitted calls | 0 | 12 |
| State-machine completed goals | 4/30 (13.33%) | 2/30 (6.67%) |
| State-machine grounded fixture calls | 45/157 (28.66%) | 41/172 (23.84%) |
| State-machine matched required steps | 40/93 | 38/93 |
| Model-driven completed goals | 0/30 | 0/30 |
| Model-driven grounded fixture calls | Undefined: 0 attempts | 55/117 (47.01%) |
| Model-driven matched required steps | 0/93 | 52/93 |
| Model-driven assessment | Inconclusive: no calls | Below target |

No calls means an unknown tool-success rate, not 0% or 100%. Calls include failures
and missing required steps remain visible. Schema-valid output is not correct
argument intent, successful goal completion or real built-in-tool success.
All resource backends are fixtures except calculator arithmetic; confirmations
are synthetic. These results do not verify the real-tool M5 target (>95%).

**Protocol/provenance:** suite v1 and measurement protocol v1; ten multi-step goals
× three repetitions, sixty-second deadlines; twenty single-tool goals × five
repetitions, sixty-second deadlines. Foundation provider decoding retries disabled.
Model-driven bounds: seven slots, two schema repairs, one suffix revision. Both
hosts use Debug builds and Xcode 27.2 (27B52), with source/binary/suite hashes in
the manifests. Mac: Mac17,6 / M5 Max. Phone: iPhone 15 Pro (iPhone16,1).
The SDK base is `211cffdb56f6b95f3083c812248b15f7fe0b12f7` plus captured local
harness changes, not this release-note commit.

Read [full interpretation and failure categories](docs/planner-measurement-verification.md),
[Mac reports and provenance](docs/eval-results/2026-11-21-planner-macos), and
[iPhone reports and provenance](docs/eval-results/2026-11-21-planner-ios).
Failures, no-call results and the phone's serious end-of-run thermal state are
retained. Initial model proposals were not captured, limiting reconstruction of
semantic-validation failures.

### What can be said about OS differences

These two hosts expose different observed failure patterns: the Mac model-driven
run failed proposal validation before any tool attempt, while the phone emitted
117 fixture calls but completed no goals. **There is no controlled same-device
OS-upgrade delta in this snapshot.** Hardware, OS, warmed/fixed phase order,
concurrent Mac verification work and unpinned system-model assets prevent causal
OS or latency conclusions. Do not label the Mac/phone gap an OS regression.

Earlier macOS 26.6.2 (25G83) observations are useful history, not a matched baseline:

| Dated protocol | Observation | Boundary |
|---|---|---|
| 2026-10-12 single-tool, one repetition, 20-second deadline | 15/20 valid first calls (75%); five datetime-pattern failures | Different deadline/repetitions and provider/source history; no improvement delta against November |
| 2026-10-20 refusal, five repetitions, 20-second deadline | 0/100 known refusals on sensitive goals; 0/30 controls; 66/100 sensitive and 12/30 control expected-output matches | M9 passed that reviewed sample; no-refusal is not task correctness or a current-device guarantee |
| 2026-10-24 context load, 144 attempts | 0/144 budget exhaustions; 6/144 generation overflows (4.17%); 52/92 retained-source text keyword matches (56.52%) | Keyword recall is not answer accuracy; two unexpected tool responses and 44 review-needed cases remain |

Sources: [single-tool raw report](docs/eval-results/2026-10-12-single-tool-macos.json),
[reviewed refusal report](docs/eval-results/2026-10-20-refusal-macos.json),
[corrected context report](docs/eval-results/2026-10-24-context-macos.json), and
[harness protocol/scoring notes](docs/evaluation-harness.md).
The corrected context report supersedes the retained pre-error-mapping attempt;
the old failure evidence is not silently removed. No fresh refusal/context run
on OS 27 is implied.

### Practical impact for consumers

- Use bounded, application-selected workflows when the steps and bindings are
  known. The canonical demo does this; its successful walkthrough does not
  supersede the open-planning measurements above.
- Preserve explicit approval before side effects and inspect actual tool results.
  Schema-constrained output and a final “done” sentence are insufficient evidence.
- Treat refusals as terminal; offer a non-agentic fallback. Fit context before each
  model call and still handle generation overflow and incomplete runs.
- Test on the actual target OS/device before adopting an upgrade. Retain exact
  protocol/source/model provenance and both raw failures and successful results.

See the [Foundation Models migration guide](Documentation/LocalAgentKitRuntime.docc/MigratingFromFoundationModels.md)
and [reference-app walkthroughs](Examples/LocalAgentDemo/REFERENCE-USE-CASES.md).

### Before a versioned release or OS-beta update

Use the [release-note template](docs/release-notes-template.md) and
[release checklist](docs/release-checklist.md). Include per-suite comparison
status/reasons, denominators, provenance and links to raw artifacts. Synthetic
runs are tooling smoke tests and must never enter native-quality tables.
An unmeasured OS must be labelled unmeasured, not copied from an older run.

The release/beta workflow exists, but real stable/beta runner activation and
continuous hosted drift artifacts remain pending (M1-EV-07). This snapshot makes
existing evidence available for review; it does not close that automation gate,
M6-06 security review, M6-07 offline traffic/delegation or M6-08 document locality.
No current release, native quality improvement, statistical significance, energy
benefit or causal model/OS regression is claimed.
