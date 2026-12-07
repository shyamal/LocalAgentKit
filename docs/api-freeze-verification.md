# M6-03 API freeze verification — 2026-12-07

Contract: `1.0-candidate-2026-12-07`. The source candidate is frozen, not released.
See [the guarantee](../Documentation/LocalAgentKitCore.docc/APIStability.md),
[baseline procedure](../API/README.md) and decision 0011.

## Captured boundary

- Freshly built seven library products on arm64 macOS and cross-compiled arm64 iOS.
- Separate baselines: 1,173 declaration records each, including an empty AppIntents product.
- Records retain compiler spelling, generic/conditional-extension constraints, conformance,
  inheritance, availability and actual exported accessors; manifest products/platforms/tools
  requirements are compared too. Absolute checkout paths and compiler identities are not
  persisted. Compiler/SDK provenance is retained but does not itself trigger API drift.
- Extraction uses fresh temporary graph directories, avoiding stale extension graph files.
- The older M6-01 review's 1,174 count included one extension container. Direct extraction
  includes its members instead. Nested types are consistently qualified. No SDK source API
  was removed or changed by this task; the dated review artifact remains unmodified.
- Current provenance: Apple Swift 6.4.2 / SDK 27.2, targeting manifest floors 26.4. This does
  not prove equivalence across all toolchains or raise the manifest's Swift tools 6.2 floor.

## Validation

- Both platform check commands passed against the recorded baselines without recording.
- Real negative integration: a baseline requiring a deliberately missing declaration failed
  with the API-drift diagnostic, and hashes of both checked-in snapshots stayed unchanged.
- Plain-import compiler check: AgentViewModel.state is readable; assigning it fails because
  its setter is inaccessible. API-digester metadata records only its public getter despite
  symbol graphs printing get/set. Inherited property defaults resolve to their originating
  compiler identity; missing accessor evidence fails closed.
- Twelve new Python functions test removals/additions, signatures/setters/concurrency/defaults,
  conformances/availability/generic/extension constraints, products/floors/tools/contract and
  module/target changes, ignored provenance/file relocation, accessor metadata and CLI record
  protection. All 98 Python checks passed.
- Full and offline Swift suites: 909 registered functions passed; warning-free Swift build.
- External FirstAgent and CustomTool packages compiled and ran with plain imports and scripted
  providers, each executing its expected single tool call.
- Strict DocC build and route checks passed: six modules, 11,369 internal references.
- Thirty-six local Markdown targets, workflow actionlint, layering and whitespace checks passed.
- Core: 99.80% (993/995); Runtime: 98.53% (2944/2988).
- Combined coverage: 98.85% (3937/3983), up 0.03 percentage points from M6-01 (Core unchanged,
  Runtime up 0.04). No library engine source changed; this is an observed check result, not
  a claim that API freezing improved runtime coverage or performance.

## Limits

The checker is an exact change-review gate, not an automatic compatibility/ABI prover or
human approval system. Bodies, implementation constants, CLI flags, data/report formats,
network/permission behavior, model reliability and resource use need their existing tests
and release review. CI wiring is locally validated; hosted execution awaits the PR.
No native generation, user records, physical-device interaction, signing, tag, release or
production-gate completion is introduced. M6-04 onward remain open.
