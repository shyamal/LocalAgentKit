# M6-04 host performance review — 2026-12-07

The scoped [performance review](../Benchmarks/PerformancePass/README.md) and
[machine-readable replay](../Benchmarks/PerformancePass/results/2026-12-07.json)
record available-baseline latency/memory and exposed system-model lifecycle observations.
This completes the host pass, not a phone/battery acceptance or global model-memory claim.

## Measurements

- The unchanged retrieval workload completed 48 query processes, 1,440 timed queries and
  eight separate preparation processes. The compact-store source hashes match M3-12.
- At 5,183 passages, file query p95 is 5.16/5.94 ms for 384/512 dimensions, peak query RSS
  63.9/75.5 MiB and fresh-instance load at most 35.35 ms. Memory-store p95 is 2.19/2.64 ms.
- All four applicable cells meet the original exploratory host targets. All file snapshots
  fit the SDK default 32 MiB (largest 30.29 MiB); query p95 across all cells is at most 12.23 ms.
- Preparation max RSS is 121.41 MiB and max initialization 223.18 ms, including fixture work.
- Host: Apple M5 Max, macOS 27.2.1 (26B131). OS/Python/reported Swift host context differs from
  the prior compact baseline, so the observed lower p95/RSS is not attributed to an SDK fix.
- The new release lifecycle protocol completed nine caller processes: three controls and
  six native model processes with 24 valid readiness responses. Every recorded thermal
  sample was nominal. Lazy first-response p50/p95 is 181.90/561.12 ms; prewarmed 231.02/231.83 ms.
  Later-response p95 is 172.78/168.84 ms, with nine samples per model mode. Three first samples
  per mode make nearest-rank p95 the maximum, not a population latency guarantee.
- Including setup and the actual fixed prewarm wait, first verified sample p50 is 184.91 ms
  for lazy and 2,281.08 ms for prewarmed. No default prewarm change is justified from this study.
- Native caller-process peak RSS is 20.63/20.72 MiB, versus a retained 9.23 MiB control.
  It excludes other services and must not be called total model memory or baseline-subtracted
  weight size. Post-scope snapshots do not prove model unloading.

The installed SDK still exposes prewarm but no system-model unload/evict/purge API. Thus
true cold model-load completion and forced unload remain unmeasured/not exposed, not zero.
The SDK-surface checksum receipt is retained with the performance comparison.
Decision 0005's OS-owned lifecycle remains appropriate. No SDK refcount/cache, byte-limit,
algorithm, frozen API or default behavior was changed.

## Invalid run handling

The first new lifecycle run used an incorrect attosecond-to-millisecond divisor. All of its
metrics are excluded. The raw run remains under `macos-2026-12-07-invalid-timing` with an
INVALID.md explanation. The correction precedes the accepted run; Duration unit regressions
and process-timeout-range validation now catch that error. A retained-data test rejects the
invalid archive even though its original, insufficient validator had marked samples valid.
No historical raw timings were repaired or pooled into accepted statistics.

## Validation

- Two standalone Swift duration-test functions and all 109 Python checks passed. Eleven added Python
  functions cover lifecycle validation/denominators/setup cost, failure and thermal exclusion,
  invalid timing/unload claims, raw-report replay, workload matching and missing/edited evidence.
- Full/offline SDK suite: 909 registered functions; warning-free root and release harness builds.
- Frozen macOS API check passed (1,173 records). No library source or API changed; iOS/physical
  performance was not measured by this host task.
- Strict benchmark formatting, layering, whitespace and workflow actionlint checks passed.
- Core/Runtime coverage: 98.85% (3937/3983), unchanged from M6-03; Core 99.80%, Runtime 98.53%.
- Accepted raw model logs were checked for local checkout/user/team/authorization strings;
  none were present. Inputs and retrieval fixtures are synthetic; no user documents are read.
- CI now runs only lifecycle unit/format checks, not hardware performance thresholds or generation.
  Hosted execution remains to be checked on the PR.

## Limits and next gates

The native prompt is a tiny readiness request, not a multi-step agent quality or long-session
resource benchmark. Fresh caller processes do not reset shared OS model caches; the invalid
attempt and other applications may have warmed them. Exact model-asset revision/residency is
not captured. Old Phase 0 direct-session timings are context, not a like-for-like comparison.
Retrieval capacity fixtures do not establish real-PDF distributions or quality. No leak-freedom,
cold disk, cold system model, unload, native-quality promotion, traffic-capture, battery or
physical-iPhone performance claim is made. M6-05's full phone session, external audit and
network/privacy/production release gates remain open. No release or tag was published.
