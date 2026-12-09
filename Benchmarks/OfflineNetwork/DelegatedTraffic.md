# Delegated and isolated-host traffic — M6-07 follow-up

Status: host mode was live-tested on 2026-12-09 and observed outbound traffic.
The workload window contains 92 captured packets, all carrying primary PIDs other
than the probe. SDK causality is not established by that metadata. The original
app-process trace remains valid within its own scope, and M10 remains unverified.
Raw host packet metadata stays private; a sanitized observation is retained below.

## Why the app result is insufficient

The retained trace saw the probe's four IPv4/IPv6 controls and zero matching app
packets, but excluded 95 packets during SDK work. Their ownership is unknown.
A service can have its own PID without the app's effective-PID attribution, so
adding a guessed service-name allowlist would retain a visibility gap.

The optional host mode instead selects only `dir=out` on `pktap,all`. It does not
exclude other process IDs. This can observe OS-service outbound activity, but also
unrelated traffic. Unknown direction/interface behavior, network-path controls,
platform coverage and attribution limits still need review. Host-mode traffic is
not automatically attributed to the SDK, and a single zero window is not a global
SDK guarantee. Both modes always retain `M10Verified: false`.

## Isolated-host run

Use only a dedicated synthetic test environment with no unrelated user activity.
A separate user account alone does not isolate shared OS services. Textual traces
may contain process names, addresses or DNS metadata; do not capture an active
personal/work environment or publish an unreviewed host trace. No all-process
capture is started by default. No privacy prompt is suppressed or bypassed.

In the test checkout, build the same native probe first. Then run as the normal
user in Terminal, authenticating only the capture helpers:

```bash
swift build --package-path Benchmarks/OfflineNetwork -c release
sudo -v
python3 Benchmarks/OfflineNetwork/run.py \
  --probe Benchmarks/OfflineNetwork/.build/out/Products/Release/OfflineProbe \
  --scope isolated-host --acknowledge-isolated-host \
  --output /tmp/lak-offline-isolated-host-run-1
```

Use a fresh output directory. Omitting the acknowledgment rejects the run before
any command or SDK workload starts. Root SDK launch remains forbidden. Captures
retain private mode-0700 directories and the existing deadlines, cleanup behavior,
source executable hash, window bracketing and five-second tail. See the
[base protocol](README.md) for cleanup and report interpretation.

Every positive-control phase must identify an actual packet from the native
probe PID on lo0, with the expected IPv4/IPv6 address, UDP port 9, 11-byte payload
length and a packet timestamp inside that native phase. An unrelated host packet
cannot satisfy this control merely because capture statistics are nonzero.
The same stricter control validation also replays the existing app-only trace.

Host mode reports `no-isolated-host-outbound-packets-observed` only when all
protocol, capture and control checks pass and the workload count is zero. Any
workload packet produces `isolated-host-outbound-packets-observed`, with no claim
about SDK causality. Missing controls or failed work produce `inconclusive`.
An exit-zero scoped observation is not a completed M6-07 gate.

## Proposed remaining coverage matrix

This is a maintainer proposal for agreeing the representative verification scope,
not an automatic expansion of product requirements or completed evidence.

| Profile | Existing evidence | Remaining capture boundary |
|---|---|---|
| macOS default model + NaturalLanguage RAG + conversation memory + calculator | Successful native turns and live app-process capture | Isolated-host observation, delegated/unattributed traffic, controls on applicable non-loopback network paths |
| Local persistent memory/vector/document loading | Source/unit controls; separate locality gate M6-08 is open | Explicitly local fixture volumes, backing-provider behavior, reads/writes and exports during a captured window |
| Configured offline vision/speech/Core AI adapters | Separate functional/device evidence elsewhere; not exercised by this network probe | Agree applicable adapters/platforms, prepare assets explicitly outside measurement, then capture actual calls with controls and no silent substitution |
| Physical iPhone | M6-05 resource run is not traffic proof | Authorized RVI/device capture tooling, native synthetic host, interface coverage and OS-service attribution; current RVI utility is unavailable |

Preserve failed/noisy runs. Do not subtract an idle baseline to turn nonzero
traffic into zero, infer owners from destination alone, or ignore unknown packets
because a service name looks familiar. Record whether packets were attributed,
unattributed or excluded; agree exclusions explicitly before a completion claim.
Retain private evidence until packet metadata has been reviewed for publication.

## Instruments exploration

The installed toolchain provides Network and Foundation Models templates. Only
configuration/template discovery was performed; no Instruments recording was
started. The [Network instrument](https://developer.apple.com/documentation/foundation/analyzing-http-traffic-with-instruments)
can retain unencrypted HTTP information, while the
[Foundation Models instrument](https://developer.apple.com/documentation/foundationmodels/analyzing-the-runtime-performance-of-your-foundation-models-app)
can expose prompts and tool/model activity. They are not treated as substitutes
for all-protocol packet capture or proof of delegated traffic completeness.

For any later attributable review, retain the candidate/build/OS configuration,
exact scope and command, controls, source and trace hashes, native completion,
packet/drop counts and collection limitations. No packet trace, Instruments
recording or independent security audit is manufactured by this follow-up.

## Recorded host observation — 2026-12-09

Run `2E65EC09-7585-452E-A3D0-5D51E43C08C4` passed capture/protocol checks,
including the probe's four actual loopback control packets, and completed both
agent turns. The workload window captured 92 outbound packets and excluded 95
packets through the direction metadata filter. Those two counts describe different
sets; they must not be added, subtracted or confused with kernel packet loss.

All 92 captured workload lines have a positive primary PID other than the probe's;
zero carry the probe's primary PID. Other application and OS-service labels are
visible. Printed primary PID is not effective/responsible-process attribution, so
this does not rule out delegated SDK work. The trace is neither a no-traffic pass
nor proof of SDK leakage. No destinations or timing coincidence are used to infer
SDK causality. Isolation was caller-declared, not independently established.

`results/macos-host-observation-2026-12-09` contains only endpoint/label-free
summaries, native protocol events and provenance hashes. Raw packet stdout/stderr
remain in the private local report directory; they are not copied into the repo.
These public summaries cannot independently reproduce packet attribution without
those private artifacts. Treat the /tmp location as temporary storage, not durable
retention. The original app-only and host traces are separate runs and must not be
combined to attribute these 92 packets to, or away from, the SDK.

The count-only attribution helper handles process labels with parentheses and
truncated parentheses; a narrow label regex would incorrectly leave valid lines
unparsed. Reproduce locally while the private report exists:

```bash
python3 Benchmarks/OfflineNetwork/attribution.py \
  /tmp/lak-offline-isolated-host-run-1 \
  --expected-run-id 2E65EC09-7585-452E-A3D0-5D51E43C08C4 \
  --output /tmp/lak-host-attribution-reviewed.json
```

Remaining: agree a genuinely controlled test environment, representative adapter
matrix, non-loopback path controls and effective/responsible OS-service attribution.
Do not repeatedly rerun until a zero window appears or subtract background traffic
to manufacture a pass. M6-07 remains open.
