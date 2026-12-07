# M6-04 scoped host performance pass — 2026-12-07

The retained [comparison](results/2026-12-07.json) replays raw retrieval and lifecycle
observations before reporting results. This is a host/workload review, not a universal SDK
SLA, an optimization attribution or physical-iPhone acceptance.

## Retrieval against the compact-store baseline

The workload/hash match the M3-12 compact baseline: 48 fresh query processes, 1,440 measured
queries and eight preparation processes across file/memory, zero/1,000/5,183/10,000 passages
and 384/512 dimensions. Both measured store source hashes are unchanged. The OS, Python and
reported Swift host context differ; lower numbers cannot be attributed to an SDK code change.

At the pinned 5,183-passage assessment size:

| Store | Dims | Prior p95 ms | Current p95 ms | Prior/current caller peak RSS MiB | Current max fresh-file load ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| file | 384 | 5.83 | 5.16 | 75.1 / 63.9 | 34.32 |
| file | 512 | 6.55 | 5.94 | 90.9 / 75.5 | 35.35 |
| memory | 384 | 2.35 | 2.19 | 28.2 / 27.9 | — |
| memory | 512 | 3.50 | 2.64 | 34.1 / 32.4 | — |

All four applicable cells meet the preselected exploratory host targets: query p95 ≤100 ms,
peak RSS ≤256 MiB and, for files, reopen ≤1,000 ms. All compact file snapshots fit the SDK's
32 MiB default; the benchmark still explicitly uses its original 256 MiB test ceiling.
The largest query p95 across all cells is 12.23 ms. Preparation peaks at 121.41 MiB RSS
and 223.18 ms initialization (including fixture generation/encoding/write). No ANN/cache
change or byte-budget increase is justified by these host observations.

Files can be cached by the OS. Reopening is a fresh instance, not cold disk. Caller peaks
include runtime/fixtures/serialization; they are not index-only resident memory or live heap.
The vectors/text are deterministic capacity fixtures, not user-PDF distributions or relevance
labels. Retain controls and raw repeats rather than subtracting or extrapolating them.

## Exposed model lifecycle

The [new lifecycle baseline](../ModelLifecycle/README.md) has 24 valid native readiness
responses across six fresh caller processes, plus three non-generating controls. It reports
construction, prewarm dispatch, response-only and setup-inclusive latency and caller memory.
It does not measure an OS model's actual cold load, service-wide memory or forced unload;
those controls are not exposed. Post-scope caller snapshots are not proof of unloading.

The system model remains lazy and OS-owned; no SDK refcount/cache or automatic prewarm policy
is introduced. The native caller's approximately 21 MiB peak must not be presented as the
memory footprint of all model weights/services. Phase 0's direct-session timing is historical
context, not a compatible rate comparison. The retained invalid timing attempt is excluded.

## Reproduce or replay

Build/run retrieval with Benchmarks/RetrievalScale/README.md, then lifecycle with its README.
Run them serially after release compilation. Use new output directories; do not overwrite
retained evidence. Replay the accepted comparison:

```bash
python3 Benchmarks/PerformancePass/compare.py \
  --baseline Benchmarks/RetrievalScale/results/macos-compact-2026-11-12 \
  --current Benchmarks/RetrievalScale/results/macos-production-pass-2026-12-07 \
  --lifecycle Benchmarks/ModelLifecycle/results/macos-2026-12-07 \
  --output /tmp/lak-performance-comparison.json
```

The comparison rejects workload mismatch, missing/duplicate processes, malformed metrics and
saved summaries that do not replay from raw samples. It exits unsuccessfully for exceeded
applicable host targets or incomplete lifecycle coverage. A successful exit is not a cold
model/unload/phone-energy certificate; those fields remain false explicitly.

Battery/thermal profiling of a full phone agent session remains M6-05. Network/privacy capture,
external security audit and production release readiness retain their separate gates. No
frozen library API, storage format, default policy or SDK algorithm changed in M6-04.
