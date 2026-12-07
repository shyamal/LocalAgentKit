# System-model caller lifecycle (M6-04)

This standalone release executable measures the SDK's public FoundationModelProvider
with one synthetic readiness prompt. It reads no user documents and performs no real tool
calls. The pinned workload is workload.json: three fresh processes per control/lazy/prewarmed
mode, one first response plus three later responses per model process, fixed shuffled order,
and a two-second wait after a prewarm request. Responses must be the readiness word
(case/whitespace normalized; ready, ready. and ready! are accepted).

## What the measurements mean

- Construction measures the provider's initializer, not completion of loading model weights.
- Prewarm dispatch measures a request/hint; the API does not expose its completion. The
  first-response inclusive timer includes construction, dispatch, actual wait and the first
  verified sample. Response-only timings intentionally exclude the prewarm wait.
- Every SDK generation uses a fresh session; later samples are later calls in the same
  caller process, not repeated calls on one retained session.
- Fresh caller processes do not imply a cold OS model, cold disk or cleared shared cache.
  Other apps and previous runs can warm the system. No cache purge/reboot is attempted.
- `/usr/bin/time -l` reports whole caller-process high-water RSS and footprint in macOS
  bytes. This includes imports/runtime/encoding and excludes memory in other services.
  The control is retained, not subtracted to manufacture a model-size estimate.
- task_info snapshots observe the caller before work, after responses and after the local
  provider scope returns. That last snapshot does not prove deallocation or model unloading.
- The installed Foundation Models system-model API exposes no unload/evict/purge control;
  decision 0005 still applies. unloadSupported is false and a missing/null unload duration
  means unavailable, never zero. These measurements do not cover a custom backend's weights.

The runner validates statuses, sample counts/indices, finite nonnegative durations bounded
by the process deadline, setup-inclusive timing, repetition sets and macOS resource counters.
Only complete processes with four valid responses and nominal/fair recorded thermal states
contribute latency summaries. Failed/unavailable responses remain visible and cannot become
fast successes. A timeout kills the owned caller process group and leaves incomplete evidence;
it does not claim to unload Apple's system service. No assets/settings are installed or changed.

## Accepted 2026-12-07 run

Apple M5 Max, macOS 27.2.1 (26B131), Swift 6.4.2; release executable. All 24 responses
were valid across six model processes; three additional controls made no generation calls.
First-response p50/p95 use only three samples per mode (nearest-rank p95 is the maximum).
Later-response summaries use nine per mode. These are descriptive observations, not confidence
intervals, a representative agent workload or a latency SLA.

| Mode | First response p50/p95 ms | Later response p95 ms | First verified sample including setup/wait p50 ms | Caller peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| control | — | — | — | 9.23 |
| lazy | 181.90 / 561.12 | 172.78 | 184.91 | 20.63 |
| prewarmed | 231.02 / 231.83 | 168.84 | 2281.08 | 20.72 |

A roughly 21 MiB caller peak is **not total model memory**. No global model-residency,
load-completion, forced-unload, leak-freedom, battery or physical-iPhone claim follows.
These samples do not support changing the SDK's lazy/default lifecycle policy. The old
Phase 0 direct-session measurements used a different process/protocol/OS context; this
provider-level protocol starts a new baseline rather than claiming a comparable speedup.

Accepted [raw runs](results/macos-2026-12-07/runs.json), [summary](results/macos-2026-12-07/summary.json)
and [provenance](results/macos-2026-12-07/manifest.json) retain source/workload/binary hashes,
SDK commit, host/toolchain identity, statuses, raw stdout/stderr and all samples.
The [invalid timing attempt](results/macos-2026-12-07-invalid-timing/INVALID.md) is retained
but excluded: it used an incorrect attosecond conversion. Regression checks reject that
archive and protect subsecond/whole-second units. Its timing numbers must never be pooled.

## Reproduce

```bash
swift test --package-path Benchmarks/ModelLifecycle
swift build -c release --package-path Benchmarks/ModelLifecycle
model_binary="$(swift build -c release --package-path Benchmarks/ModelLifecycle --show-bin-path)/ModelLifecycle"
python3 Benchmarks/ModelLifecycle/run.py --binary "$model_binary" --output /tmp/lak-model-lifecycle-new
```

The output directory must be empty. Run serially after compilation, without other benchmarks,
on an Apple Intelligence-capable Mac with existing local model availability. The runner has
no model-asset download flow. Keep the host/environment context when comparing future runs;
an unavailable model or thermal interruption is incomplete coverage, not a performance pass.
