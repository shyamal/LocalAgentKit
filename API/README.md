# Frozen 1.0 API candidate

Contract: `1.0-candidate-2026-12-07`. Status: **API candidate frozen, package unreleased**.
The [stability guarantee](../Documentation/LocalAgentKitCore.docc/APIStability.md) defines
what is protected. This is not a release, an ABI promise or production-readiness approval.

The baselines in `1.0-candidate/` contain compiler-captured library declarations for arm64
macOS and iOS, each targeting the manifest's 26.4 floor with SDK 27.2 / Swift 6.4.2.
Each has 1,173 declaration records across the seven library products. The supported manifest
floor remains Swift tools 6.2 and iOS/macOS 26.4; capture provenance is not a claim that every
Swift/SDK combination was tested. Keep compiler and SDK versions matched as Xcode requires.

AppIntents has zero declarations and remains a reserved placeholder. The earlier M6-01
inventory remains an unchanged review record. Its 1,174 count included an extension-container
record emitted by SwiftPM. The freeze extractor emits extension members directly, excludes
that container and consistently qualifies nested types. No library declaration was removed
between the review and this freeze. Do not compare counts from different extraction modes
as if they were an API regression.

## Check without modifying the baselines

```bash
python3 Scripts/check-public-api.py --platform macos
python3 Scripts/check-public-api.py --platform ios
```

Both commands build the seven library targets and extract fresh graphs into an isolated
temporary directory. iOS builds use a separate scratch directory (`.build/api-ios` by
default; override with `--ios-scratch`). There is no native model, user-data access or signing.
The installed Xcode must supply the selected platform SDK and compiler tools. Missing
modules, compiler/extractor failures or missing accessor evidence fail the check.

The checker compares product/module sets, manifest platform/tools requirements, declaration
spelling (including emitted isolation/async/generic/default-argument information), enum
cases, conformance/inheritance, generic and conditional-extension constraints, availability and
public accessor sets. Source file relocation,
comments and toolchain provenance alone do not count as an interface change. SDK/compiler
changes that alter extracted interfaces still fail for review; the checker does not silently
skip them. CI checks both platforms and never records baselines.

Symbol graphs can print private(set) observable properties with `{ get set }`. The separate
`accessors` field comes from swift-api-digester and describes what consumers actually see.
For example, AgentViewModel.state has only `get`. Inherited default-property accessors are
resolved through their originating compiler identity. Reading the printed declaration alone
is insufficient to decide setter visibility.

## Review a proposed change

An addition fails just like a removal: this is an exact review gate, not an automatic
SemVer classifier or a proof of all Swift source/behavioral compatibility. Review the
reported change under the [versioning policy](../Documentation/LocalAgentKitCore.docc/VersioningAndDeprecation.md)
and [release checklist](../docs/release-checklist.md). Do not blindly regenerate snapshots
to make CI green. A baseline diff belongs in the same reviewed change as its rationale,
consumer compilation evidence and migration instructions when needed.

Before the first 1.0 release, compatible additions may amend this candidate after explicit
review. An incompatible candidate revision needs a decision record, new contract identity
and migration notes; it must not be described as preserving the old freeze. After 1.0,
incompatible changes require the major/deprecation rules, and the released contract must
remain available as historical evidence. This repository has no release tag yet.

Explicit local capture for a reviewed proposal (use a temporary path first):

```bash
python3 Scripts/check-public-api.py --platform macos --record --baseline /tmp/proposed-macos-api.json
python3 Scripts/check-public-api.py --platform ios --record --baseline /tmp/proposed-ios-api.json
```

Recording needs an explicit output path and is forbidden when CI is set. Never overwrite
a released historical contract. The script does not authorize updates, change a package
version, infer a compatible bump, tag a commit or publish a release. The normal check never
writes a baseline. Branch protection and human approval are repository-maintainer concerns;
the script does not claim to enforce them.

## Boundaries of the automated check

Method bodies, stored constant values not emitted in declarations, resource use, permissions,
network behavior, tool descriptions/names held in implementation, native-model reliability,
CLI flags and data/report schemas need their existing tests and human release review.
The library baselines do not replace those checks. The package-wide versioning policy still
covers documented CLI/data contracts even though internal EvalSupport source is not a
consumer library. No cross-SDK ABI, binary-layout or universal platform-equivalence proof
is made by recording two platform snapshots.
