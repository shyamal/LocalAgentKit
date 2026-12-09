# Same-run paired capture — M6-07

Status: live paired capture validated on 2026-12-09; host traffic remains unresolved.
M10 remains open.
The earlier app-only and host traces use different run IDs and cannot establish
same-run app/effective-PID versus host relationships.

`paired.py` runs the existing synthetic native probe once. For every protocol phase
it starts the all-host outbound capture first, then the app/effective-PID capture.
Only after both tcpdump listening messages does it release the native phase.
The app capture stops first and host capture stops last, so the host window must
enclose the app window. Both include the existing five-second workload tail.

The capture files remain separate under `app/` and `host/`, but share the native
PID, run UUID, binary hash and byte-identical event transcript. Each stream must
independently pass the existing native-phase, control-packet, timing, hash, drop
and completion checks. The paired analyzer additionally rejects mismatched
identities/transcripts/scopes, non-enclosing windows and app packet counts greater
than the enclosing host count. This is metadata affiliation, not complete causality.

## Live procedure

Use a dedicated synthetic test environment: this mode includes other processes'
outbound metadata. Close unrelated activity; do not run on an active personal/work
session or publish raw host traces without review. The controller and SDK run as
the normal user. Only capture helpers and their stop signals use sudo. No capture
starts without the explicit isolation acknowledgment. Root SDK launch is rejected.

From the test checkout (build before capture if the native binary is absent):

```bash
swift build --package-path Benchmarks/OfflineNetwork -c release
sudo -v
python3 Benchmarks/OfflineNetwork/paired.py \
  --probe Benchmarks/OfflineNetwork/.build/out/Products/Release/OfflineProbe \
  --acknowledge-isolated-host \
  --output /tmp/lak-offline-paired-user-run-1
```

Choose a fresh directory for each attempt. Existing reports are never overwritten.
The root report directory and both stream directories use mode 0700. The native
protocol, capture readiness and stop operations are bounded; failed phases/refusals
stop the attempt without retries. As with the standalone runner, revoked capture
credentials or abrupt controller termination may require manual cleanup. A stream's
`run.json` records `cleanupRequiredPID` when a capture cannot be signaled; stop that
exact process with `sudo /bin/kill -INT <pid>` before continuing. Do not leave it running.

The top-level summary reports:

| Observation | Meaning |
|---|---|
| `app-or-effective-pid-packets-observed` | Matching app/effective-PID metadata was observed during the workload; inspect the private traces before interpreting the request or cause. |
| `host-traffic-with-unresolved-delegation` | The matching app stream was quiet while the enclosing host stream was not; missing responsible/effective attribution can still hide delegated work. |
| `no-outbound-packets-in-observed-windows` | Neither stream observed outbound packets during these validated bounded windows. |
| `inconclusive` | One stream failed its own checks or the pair lacks consistent same-run/window evidence. |

Exit 0 is reserved for a validated zero-window observation; traffic or incomplete
checks return exit 2. **Every result still reports `M10Verified: false`.** No
background subtraction, owner inference from destination, global silence guarantee
or automatic completion of M6-07 is introduced. Capture helpers themselves may
contribute observer-related host activity; do not label such packets SDK-caused
without evidence. Do not rerun repeatedly just to find a zero window.

Reinspect while the private report is available:

```bash
python3 -c 'import sys,json; sys.path.insert(0,"Benchmarks/OfflineNetwork"); from paired import analyze_pair; print(json.dumps(analyze_pair(sys.argv[1]),indent=2))' /tmp/lak-offline-paired-user-run-1
```

Tests cover all result classes and explicit rejection of different runs, PIDs,
binaries, native transcripts, scopes, capture-window containment and count-subset
violations. Privilege tests require isolation acknowledgment and reject root before
any subprocess starts. These pair-consistency tests use mocked validated per-stream
reports; the existing analyzer tests exercise the per-stream protocol and recorded
app trace. No mocked capture is reported as physical evidence. Full delegated and
unattributed OS-service, non-loopback path, adapter/platform and iPhone coverage
remain under the [open follow-up matrix](DelegatedTraffic.md).

## Verified paired observation — 2026-12-09

Run `01646DEB-41C6-41BB-9ECF-62C016C47FE8` replays exactly: same native
PID/UUID/binary, identical native events, both streams independently valid, host
windows enclosing app windows, successful turns and all four actual control
packets in each stream. No kernel packet drops were reported. Workload counts
are app/effective-PID **0**, enclosing host **25**. This is
`host-traffic-with-unresolved-delegation`, not a no-traffic pass or leakage finding.

Of the 25 host lines, 23 carry other positive primary PIDs; two have absent or
zero primary metadata. Process labels with parentheses and separate `eproc`
fields are parsed without promoting an effective PID into a primary PID. Named
background application labels are visible, but neither these labels nor missing
metadata settle SDK responsibility. App metadata filtering excludes 56 packets
and host direction filtering excludes 32 during their respective windows; do not
subtract these counts or reinterpret metadata exclusions as kernel loss.

`results/macos-paired-observation-2026-12-09` retains sanitized paired results,
per-stream statistics, synthetic native events and hashes. Raw paired packet
metadata stays only in the private local report folder. Public summaries cannot
independently reproduce the pair without those private artifacts. No endpoints
or process labels are copied into the public evidence.

All 141 Python checks pass, including a new regression for separate primary and
effective fields. Non-loopback network-path controls, responsible/delegated OS
service attribution and representative adapter/platform coverage remain open.
No additional live capture, quiet-host retry, baseline subtraction or M10 sign-off
is implied by this review.

Pre-PR checks on 2026-12-09: warning-free SDK build, all 909 SDK functions normally
and with socket networking denied, 141 Python checks, strict formatting, layering,
Python compilation and whitespace checks pass. Core coverage is 99.80%, Runtime
98.53%, combined 98.85% (3,937/3,983 lines), unchanged from the preceding M6-07
check and above the 80% gate. The private paired trace replays exactly and retained
public/private hashes verify. No new live capture was started for these checks;
hosted CI has not been observed for this branch. SDK sources/APIs remain unchanged.
