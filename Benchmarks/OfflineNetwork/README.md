# Offline network traffic verification — M6-07 / M10

**Status: in progress; scoped live macOS capture verified on 2026-12-09.**
The same-process IPv4/IPv6 before/after positive controls each captured one packet;
the two-turn SDK workload captured zero matching outbound packets with no kernel
drops. The metadata filter excluded 95 other packets during that window, whose
ownership this trace does not establish. This is not whole-system silence or M10
proof. Initial failed-authorization evidence is retained separately. M6-06 audit,
OS-service/unattributed traffic coverage and M6-08 document-locality proof remain open.

## Workload and capture boundaries

A dedicated unprivileged Release CLI uses the real Foundation Models provider,
NaturalLanguage embeddings, an in-memory vector store and RAG, conversation memory,
CalculatorTool and two bounded agent turns with `networkPolicy: .never`. Data is
synthetic gardening/arithmetic text; no calendar, contacts, documents, microphone
or camera are accessed. Refusal, empty retrieval, failed work or timeout invalidates
the observation. There are no retry loops, provider substitutions, explicit asset
download requests or settings changes. Native/OS asset availability still matters.
This does not exercise every SDK adapter or arbitrary custom host code.

The same process emits IPv4 and IPv6 loopback UDP controls before and after the
SDK window. The runner captures each phase separately on `pktap,all`, including
loopback and tunnel interfaces, with `(pid=<probe> or epid=<probe>) and dir=out`.
There is no destination/protocol BPF filter hiding unexpected egress. Controls
use only 127.0.0.1 / ::1 port 9, not DNS or a public service. The SDK phase includes
native setup/ingestion and a five-second tail; controls are outside that phase.
A functioning control does not establish coverage of delegated OS-service traffic.

The runner retains tcpdump's textual packet metadata/summaries and final capture
statistics, not a raw pcap or hex/ASCII payload dump. Snaplen is 256; this is packet
count observation, not protocol-content analysis. Private report directories use
mode 0700 and are never overwritten. Review even metadata before publishing it.
The workload process must never run as root. Only tcpdump and its stop signal are
elevated; the Python controller and SDK remain under the normal user account.

## Prepared manual capture

[Apple's packet-trace guide](https://developer.apple.com/documentation/network/recording-a-packet-trace)
explains privileged capture. The installed macOS `man tcpdump` documents PKTAP
process/effective-process metadata, `pktap,all`, `-Q` and `-k`; `man sudo` describes
signal relay. Do not change global BPF permissions or run the SDK as administrator.
The local noninteractive sudo check requires authentication; the iPhone RVI tool
is also unavailable on this host, so no device capture is represented here.

Build first as the normal user, outside capture:

```bash
swift build --package-path Benchmarks/OfflineNetwork -c release
```

Then, in your own Terminal, from the repository root:

```bash
sudo -v
python3 Benchmarks/OfflineNetwork/run.py \
  --probe Benchmarks/OfflineNetwork/.build/out/Products/Release/OfflineProbe \
  --output /tmp/lak-offline-network-user-run-1
```

Use a fresh output path if that directory already exists. Supply any administrator
authentication only through your Terminal. The controller uses `sudo -n` and never
requests, receives or stores a password. On this toolchain, the build location is
as shown; `swift build --package-path Benchmarks/OfflineNetwork -c release --show-bin-path`
reports it if your toolchain differs. Capture starts only after the probe's ready
handshake and the tcpdump listening message. Each native boundary has a 90-second
watchdog; failed phases do not retry. SIGINT stops capture and drains statistics.
If authorization is revoked and cleanup cannot signal tcpdump, `run.json` records
`cleanupRequiredPID`; stop that exact process with `sudo /bin/kill -INT <pid>` before
continuing. That run is inconclusive. Abruptly killing the controller can also
require manual capture cleanup; do not leave a capture running unattended.

A scoped zero observation returns exit 0, but **always reports `M10Verified: false`**.
Traffic, missing authorization, incomplete work or invalid capture evidence returns
exit 2. To reinspect an existing directory without capturing or running a model:

```bash
python3 -c 'import sys,json; sys.path.insert(0,"Benchmarks/OfflineNetwork"); from analyze import inspect; print(json.dumps(inspect(sys.argv[1]),indent=2))' /tmp/lak-offline-network-user-run-1
```

## Conservative interpretation

Analysis requires exact phase ordering/identity, successful two-turn completion,
monotonic native clocks without a wall/uptime discontinuity, the declared capture
command, zero reported packet drops, successful stop, matching transcript hashes,
capture windows bracketing native work, the tail window and all four positive
controls. Missing statistics/readiness or a dead capture is inconclusive. Any
outbound packet in the SDK window is reported, including loopback; packets are
not equivalent to application requests. Inspect unexpected traffic rather than
subtracting controls or dismissing destinations automatically.

Process metadata filtering excludes packets attributed only to OS services or
without the selected PID/effective PID. Model/embedding assets, DNS delegation,
platform inference, speech/vision and provider-backed file operations may cross
that boundary. The tool cannot prove that those paths were silent. Disconnected
network interfaces or a socket-denial sandbox cannot substitute for observation
on a working network. The harness never treats missing OS-service visibility as
M10 success.

Full M6-07 closure still requires an agreed representative adapter/platform matrix,
coverage of delegated and unattributed traffic in an authorized isolated environment,
positive controls on the observed network paths, packet-loss checks, source/build/OS
provenance and explicit attribution limits. A quiet app-process window is useful
evidence within that scope, not a universal offline certification. iPhone RVI and
whole-system captures require separate tooling/authorization and careful handling
of unrelated device traffic; no blanket capture of the user's devices is performed.
Hashes detect changes relative to recorded metadata, not malicious fabrication or trusted
attestation. Capture statistics and retained packet summaries must also agree.

## Checks and retained preparation

```bash
python3 -m unittest discover -s Scripts/tests -p test_offline_network.py
xcrun swift-format lint --configuration .swift-format --strict --recursive \
  Benchmarks/OfflineNetwork/Sources Benchmarks/OfflineNetwork/Package.swift
```

Seventeen Python functions cover positive controls, nonzero workload traffic, identity,
ordering, failures, missing/ambiguous statistics, drop counts, trace modification,
window/tail/clock checks, malformed native logs, bounded output lines, privilege
preflight and rejecting root workload launch.
The complete Python suite passes 135 checks. CI is configured to compile the native probe
without running it or acquiring capture privileges; hosted CI has not been observed. Release compilation, strict formatting,
layering and workflow lint pass. A separate uncaptured native preparation completes
both real agent turns and all four loopback controls; that is functional evidence
only. `results/capture-unavailable-2026-12-07` retains the failed authorization
attempt and preparation provenance; there are no captured packet counts to interpret.

The subsequent authorization-only check (`results/authorization-check-2026-12-07.json`)
still requires a password; no tcpdump or SDK workload started. The original
authorization-attempt manifest preserves its historical tool hashes from before
malformed-output hardening. The current reader rejects malformed native events
as inconclusive and caps unterminated lines at 64 KiB rather than losing the report
or growing the receive buffer indefinitely. These authorization checks predate the scoped live capture below.

## Scoped capture verified on 2026-12-09

`results/macos-app-process-2026-12-09` retains run
`BB1BEB8C-15C7-414A-A22F-C3D138FDA50C`: five cleanly stopped capture windows,
all four observed IPv4/IPv6 loopback controls, zero matching workload packets,
zero reported kernel drops and successful completion of both native agent turns.
The workload window includes a five-second tail. Native identity, window bracketing,
clock consistency, transcript hashes and executable hash match the prepared binary.
The analysis replays without inconclusive reasons.

The workload capture also reports **95 drops by metadata filter**, not by kernel.
Those are packets outside the selected PID/effective-PID/direction filter; this
trace does not identify their owners or establish whether any were delegated SDK
traffic. They are neither attributed to the SDK nor treated as proof of no
OS-service traffic. Replay summaries expose these counts separately.

`recorded-summary.json` preserves the original output; `summary.json` adds the
metadata-filter counts from the same raw evidence. The manifest records both
retained tool hashes and the replay analyzer hash, plus artifact hashes. Source
hashes at retention are not capture-time attestation. A regression test replays
this artifact, requires the excluded-packet count to remain visible and asserts
`M10Verified: false`. Full M6-07 remains open.

## Delegated-traffic follow-up

[Isolated-host capture and remaining scope](DelegatedTraffic.md) documents the
opt-in all-process outbound mode, privacy boundaries and proposed adapter/platform
matrix. Host mode has now been live-tested and observed 92 workload-window packets; it is never started by default.
App mode is unchanged; both modes require the actual probe's IPv4/IPv6 packet
identity and timestamp, rather than accepting unrelated background packets as
positive controls. Seventeen network tests and all 135 Python checks pass.

The host-mode follow-up observed nonzero traffic and does not close M10. Its
[recorded interpretation](DelegatedTraffic.md#recorded-host-observation--2026-12-09)
explains primary-PID versus delegated causality and private raw-trace handling.

## Pre-PR verification — 2026-12-09

Warning-free SDK and standalone Release builds pass. All 909 SDK functions pass
normally and with socket networking denied; 135 Python checks pass, including
17 capture/attribution functions. Strict formatting, layering, workflow lint and
whitespace checks pass. Core coverage is 99.80%, Runtime 98.53%, combined 98.85%
(3,937/3,983 lines), above the 80% gate and 0.03 percentage points above the prior
98.82% combined result, with SDK sources unchanged. Retained app-trace replay and
public artifact hashes verify. No new capture is implied by these build/test checks,
and hosted CI has not yet been observed for this branch. M6-07 remains in progress.

## Same-run pairing follow-up

[Paired capture](PairedCapture.md) provides two enclosing, simultaneous capture
streams around one native workload. It does not combine the earlier separate runs
or infer away the host packets. Five pair-consistency/privacy tests and the primary/effective-PID regression pass
with all 141 Python checks. A live pair validates same-run app/effective-PID zero
versus 25 host packets, with delegation unresolved; M6-07 remains open.
