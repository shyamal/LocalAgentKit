# Full-session battery and thermal protocol

See [the isolated probe](../../Examples/AgentResourceProbe/README.md) for the pinned workload,
measurement controls, safe report retrieval and limits. `workload.json` identifies version 2;
`inspect.py` validates raw JSONL against its byte hash and an explicitly expected fresh UUID.
The fixed calendar/goals are compiled into the probe; changes to either source or fixture
require a new recorded source/workload manifest. The accepted full protocol and its observational limits are recorded below.

## Retained interruption check (2026-12-07)

`results/iphone-release-smoke-cancelled-2026-12-07` is the final Release build's
fresh, synthetic short smoke attempt. It was cancelled at 45.31 seconds after five
complete four-turn sessions. The inspector correctly reports `complete: false`,
`batteryEligible: false`, and emits no battery drop. This is interruption evidence,
not a completed workload or battery measurement. The manifest records the exact
binary and measurement source hashes. The earlier development build completed
11 sessions in 63.91 seconds, but that observation does not substitute for final
build acceptance or the 20-minute battery protocol.

## Version 1 functional check (2026-12-07)

`results/iphone-release-smoke-2026-12-07` retains the final Release executable's
complete 66.91-second run on iPhone 15 Pro: 12 four-turn sessions (four per active
phase), 48 completed turns, 36 tool invocations and 12 fixture-only approvals.
Every session records at least five actual model calls and passing retrieval,
checklist and RAM-save checks. All sampled thermal states were nominal; peak
sampled caller footprint was 16,270,960 bytes (15.52 MiB), excluding hosted model
services. This is a short functional check, not a sustained thermal or latency
baseline. It is explicitly battery-ineligible, with no reported battery drop.

Validation: seven portable Swift functions pass normally and under Thread
Sanitizer; all 909 SDK functions pass normally and with socket networking denied;
105 Python checks pass. Strict formatting, layering, workflow lint and the signed
iPhone Release build pass (the existing App Intents metadata tool reports its
no-dependency diagnostic). CI includes offline probe tests and a generic iOS
Release compile, but hosted CI has not been observed here. SDK sources and frozen
API snapshots are unchanged. At that point, the full physical protocol and fresh report inspection were still pending.

## Refused long attempt and version 2 (2026-12-07)

`results/iphone-battery-refused-2026-12-07` retains the user's incomplete 300-second-phase
run. It stopped at 340.11 seconds after eight complete sessions, with all observed thermal
states nominal. The user reported the sensitive/unsafe-content refusal. The old logger
recorded only `interrupted`, so the failing turn/category cannot be recovered from that
artifact alone. The inspector reports incomplete and battery-ineligible; no battery drop
is emitted. Its adjacent `workload.json` is the original byte-exact v1 fixture.

Version 2 replaces the Project Atlas/handoff wording with an ordinary community-garden
meeting, blue watering can and gardening checklist, retaining four turns, real retrieval,
conversation memory and a private permission-gated RAM save. This is a prompt simplification,
not a demonstrated explanation of the earlier refusal. Guardrails remain enabled; any
refusal still stops the protocol without retries. New errors identify the failed turn and
category without retaining model text, and the app shows its report folder even on failure.
The 60-second-phase sustained diagnostic is never eligible for battery conclusions.

Nine portable checks pass, including terminal refusal at every turn and content-free
failure logging. The Python suite has 107 passing checks, including legacy failed-report
replay and refusal classification. No SDK sources or frozen API snapshots changed.

### Version 2 sustained diagnostic result

`results/iphone-v2-sustained-diagnostic-2026-12-07` contains the installed Release
build's complete 247.23-second run: 38 complete sessions, 152 completed turns,
114 tool invocations, 190 model calls and 38 fixture-only approvals, with no
refusals. Thermal samples progress from nominal through fair to serious; the
run completes with the existing opt-in thermal policy active. This is no proof
of cooling benefit or future refusal-free execution. Charging, increasing
battery level and short phases make the run explicitly battery-ineligible.
Raw logs, the exact v2 fixture, summary, source/binary hashes and inspector hash
are retained. Nine probe functions also pass Thread Sanitizer. That diagnostic alone did not satisfy the full foreground unplugged protocol gate.

## Accepted full unplugged protocol (2026-12-07)

`results/iphone-v2-battery-2026-12-07` retains the complete Release run on
iPhone 15 Pro / iOS 27.3: 1,206.01 seconds (20 minutes 6 seconds). The independent
inspector validates the expected fresh UUID, workload hash, contiguous sequence,
monotonic clock, complete phases and successful session evidence, and reports
`complete: true`, `batteryEligible: true`, with no ineligibility reasons. The
installed measurement source hashes still match the sustained diagnostic build.

| Phase | Actual seconds | Full sessions | Observed battery drop (percentage points) | Sampled thermal states |
|---|---:|---:|---:|---|
| Idle | 300.37 | 0 | 0 | nominal, fair, serious |
| Agent 1 | 303.75 | 61 | 5 | nominal, fair, serious |
| Agent 2 | 300.16 | 57 | 5 | serious |
| Agent 3 | 301.73 | 56 | 5 | serious |

The run completes 174 full sessions: 696 turns, 522 tool calls, 870 model calls
and 174 fixture-only approvals, with passing retrieval/checklist/RAM-save checks
and no refused or incomplete sessions. All battery samples are known unplugged;
brightness remains 0.6000000238, low-power mode is stable and the app remains
foreground. The largest resource-sample gap is 1.068 seconds. Battery readings
fall from approximately 40% to 25%, a 15-percentage-point observed drop.

The idle phase begins with residual elevated thermal pressure, so this is not a
thermally cold-start experiment. Serious pressure persists in the later active
phases; no critical state is observed. This single run does not demonstrate a
cooling benefit from the configured thermal policy, quantify energy, attribute
consumption exclusively to inference, or support an hourly-drain extrapolation.
A zero coarse battery change during idle does not mean zero idle energy. Sampled
caller footprint excludes model services and can miss peaks between samples.
M6-05's full-session profiling gate is complete; these limits remain part of the result.

Reproduce the recorded inspection:

```bash
python3 Benchmarks/AgentResources/inspect.py \
  Benchmarks/AgentResources/results/iphone-v2-battery-2026-12-07/workload.json \
  Benchmarks/AgentResources/results/iphone-v2-battery-2026-12-07/events.jsonl \
  /tmp/full-agent-battery-summary.json \
  --expected-run-id E533BFE4-4647-48D9-97D1-12C2BF67DBE6
```

Final pre-PR checks repeat the warning-free package build, 909 SDK functions and
network-denied suite, nine portable probe functions, 107 Python checks, strict
formatting, layering and workflow lint. Coverage is Core 99.80%, Runtime 98.49%,
combined 98.82% (3,936/3,983 lines), above the 80% gate and 0.03 percentage points
below the previously reported combined 98.85%; SDK sources remain unchanged.
Retained raw hashes and the accepted full-protocol summary replay exactly.

### Combined-branch conflict verification

Merged main's M6-04 performance pass into this branch, retaining both CI jobs
and both completed task records. The combined warning-free build, 909 SDK tests
and network-denied suite, nine probe functions, two lifecycle functions and 118
Python checks pass, along with strict formatting, layering and workflow lint.
Coverage is Core 99.80%, Runtime 98.43%, combined 98.77% (3,934/3,983 lines),
above the 80% gate; combined coverage is 0.05 points below the previous PR check
(98.82%), with Runtime 0.06 points lower and Core unchanged. SDK and measured
probe source hashes remain identical to the accepted device report. Native
measurements were not repeated for this CI/task-record conflict resolution.
