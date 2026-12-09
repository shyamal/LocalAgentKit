# Foundation Models migration (M6-12)

## Result

The Runtime DocC migration guide maps direct platform sessions to SDK model,
execution, tooling, memory and presentation boundaries. It explicitly distinguishes
single-answer features from open agent planning and covers approvals, completed
history import, refusal/error handling, streaming, cancellation and host-owned
storage/network responsibilities. Raw framework tools, transcripts and typed
`@Generable` output are not automatically converted.

`Examples/FoundationModelsMigration` compiles a direct `LanguageModelSession`
branch and a preselected no-tool SDK answer workflow. Default execution uses a
scripted provider; `--device` selects native SDK generation and `--raw` selects
the direct platform call. Native execution is never selected in CI. The existing
documentation workflow runs the scripted example and lints its source.

No SDK source, public API, manifest requirement, frozen baseline or runtime
dependency changed. The example is a separate local-path consumer package. The
package/README, Examples catalog, root README and documentation build guide link
the migration path.

## Verification — 2026-12-09

Based on main `f60f197` (M6-11 merged):

- The comparison compiles warning-free against the installed Xcode SDK, including
  `LanguageModelSession(instructions:)`, `respond(to:)` and `response.content`.
  These APIs were checked against existing platform code and then compiled;
  no framework compatibility claim is based solely on recalled signatures.
- Scripted SDK execution prints `A checklist helps you remember important steps.`
  and `Tool calls: 0`. Running the compiled binary with sockets denied produces
  the same output. No native quality or delegated-service egress claim follows.
- Strict DocC initially rejected an ambiguous overloaded `run` link. After
  disambiguation, all six conversions and 10,850 internal topic routes pass.
  Existing gates retain 1,174 documented declarations and 163 curated entries.
- All 154 Python tests pass. Workflow lint, strict example Swift format, layering,
  whitespace and 43 local link-target checks pass.

Reproduce from the repository root:

```bash
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration
python3 Scripts/build-docs.py --output /tmp/lak-migration-new.doccarchive
python3 Scripts/check-docs.py /tmp/lak-migration-new.doccarchive
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
```

## Limits

No native generation, device install, old-user-data conversion, prompt/output
parity, timing comparison or independent developer migration was performed.
The raw code compiles but its native availability/error behavior was not run.
The compiled example retains memory only for its process and performs one turn;
the guide explains follow-up reuse and explicit checkpoint ownership separately.
Documentation examples are not a promise of identical framework/runtime output.

No full root SDK suite, coverage, API-freeze or Thread Sanitizer rerun is claimed
for this guide and standalone-consumer change. Public deployment/browser rendering
remains unverified. Security, traffic/delegation, full document-locality and
independent newcomer gates stay open. No release is published by this task.
