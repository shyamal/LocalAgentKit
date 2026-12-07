# Versioning and deprecation

LocalAgentKit uses Semantic Versioning 2.0.0 for published package releases. All library
products and the evaluation executable share one package version and Git tag. A milestone
label is a roadmap target, not a released version. This policy does not publish a release
or declare production readiness. The 1.0 source candidate is now frozen under
<doc:APIStability>; stable release guarantees begin with an actual published 1.0 version.

As checked on 2026-12-07, the repository has no version tags or GitHub releases. Until a
release exists, pin a reviewed commit for reproducibility. Changes on main are development
work, not a promise that arbitrary commits are compatible.

## Choose a version

The following project rules implement [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).
Examples are hypothetical versions, not tags that already exist.

| Change | Before 1.0 | From 1.0 onward |
| --- | --- | --- |
| Compatible bug fix | Patch: 0.5.1 → 0.5.2 | Patch: 1.2.1 → 1.2.2 |
| Compatible public functionality or new deprecation | Minor: 0.5.1 → 0.6.0 | Minor: 1.2.1 → 1.3.0 |
| Incompatible public change | New minor: 0.5.1 → 0.6.0, with migration notes | Major: 1.2.1 → 2.0.0, with migration notes |
| Documentation/tooling only | No release needed; patch if released without new public behavior | Same |

Reset lower components when increasing a higher one. In this project's 0.y.z releases,
patches preserve compatibility even though major-zero APIs are still evolving. Breaking
changes before 1.0 must be called out in the next minor's notes; prefer a replacement and
warning period where practical. The stable deprecation window below does not apply to
unreleased commits, major-zero releases or prereleases.

Release tags use `X.Y.Z`, without a `v` prefix. Prereleases use forms such as
`1.0.0-alpha.1`, `1.0.0-beta.1` and `1.0.0-rc.1`; they are opt-in evaluation builds and
precede the corresponding final release. Do not use build metadata to distinguish
consumer releases. Never move or replace a published version tag or its source contents:
release a new version. A faulty published release gets a corrective release and a visible
notice, not rewritten history. Do not rewrite retained measurement evidence either.

## What counts as incompatible

Assess the highest-impact change across every product before selecting the package bump.
For stable releases this includes documented source contracts, host integration behavior,
CLI flags/output contracts and persisted-data compatibility—not just changed function names.

Examples requiring a stable major release include removing/renaming a public declaration,
reducing visibility, adding a protocol requirement without a compatible implementation,
changing argument labels/types, throwing/async/actor-isolation/Sendable requirements, or
raising the supported minimum OS, Swift compiler or build SDK requirement. Changing a
public enum can break consumer exhaustive switches; treat new cases as incompatible unless
consumer compatibility is established for the declared contract. New overloads, generic
constraints and defaulted parameters also need source-compatibility review; an additive
spelling alone does not prove compatibility.

Compatible additions that retain supported paths on older deployment targets can be minor
releases. A correction to behavior that violated the documented contract can be a patch;
a deliberate incompatible default or permission-contract change cannot hide under “bug fix.”
No version choice authorizes weaker permission tiers or implicit network access.

Experimental, opt-in or low-reliability labels describe quality, not permission to break a
public API inside a stable major. ModelDrivenPlanner remains experimental and unpromoted;
if it is included in the eventual stable public boundary, its exported interface follows
these same version rules. Internal/private and explicitly excluded nonlibrary harness
implementation details are outside the library source contract. The reserved AppIntents
placeholder is not a working integration.

## Deprecate before removing stable API

For an ordinary stable API retirement:

1. Provide a supported replacement or explain why no replacement exists. Add a working
   migration example and retain tests for both entry points while both are supported.
2. Publish the deprecation in a minor release. Keep the old declaration callable; an
   `unavailable` declaration is a removal, not a warning period.
3. Retain it through at least one subsequent stable minor release and for at least
   90 calendar days after the first stable release that deprecated it. Both conditions
   must be met. The window starts at publication, not when a PR or prerelease is created.
4. Remove it only in a new major release. Document the last supported version, replacement,
   migration steps and the versions/dates satisfying the window.

For example, if a member is deprecated in 1.4.0, at least 1.5.0 must still include it,
and at least 90 days must elapse from 1.4.0's publication before a 2.0.0 removal. Neither
1.4.1 nor 1.5.0 may remove it. A major release does not by itself waive the notice window.
This is LocalAgentKit's minimum notice rule, not a SemVer-mandated schedule or a promise
of a release cadence or indefinite backports.

Swift availability versions refer to operating systems or the Swift language, not package
versions. Use a package-version message, and `renamed` only when its fix-it is correct:

```swift
// Hypothetical example, not an API currently shipped by LocalAgentKit.
public struct ExampleCache {
  public init() {}
  public func clear() {}

  @available(*, deprecated, renamed: "clear()",
             message: "Deprecated in LocalAgentKit 1.4.0; use clear().")
  public func reset() { clear() }
}
```

Do not encode package version 1.4 as `@available(iOS, deprecated: 1.4)`. Record package
versions and removal timing in release notes. The
[Swift attributes reference](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/attributes/#available)
describes `deprecated`, `renamed`, `message` and `unavailable` diagnostics.
No existing API is newly deprecated by publishing this policy.

Urgent security corrections still follow compatibility rules. Prefer a compatible,
fail-closed correction where feasible. If safe compatibility cannot be retained, publish
a major release and explicitly document any shortened notice window and its security
reason. Do not silently remove stable API in a patch. Separate private vulnerability
handling from the public migration/advisory details appropriate for release.

## Data, reports and platform model behavior

Persistent stores, exports and evaluation reports have independent schema/protocol
versions. A package bump does not migrate data automatically. Record reader/writer support,
backup requirements and downgrade behavior. A default format change that makes data unreadable
by previously compatible stable readers requires a major release. Opt-in new formats may be
minor additions when the documented existing path remains available. Never silently destroy
user data to satisfy a new format. Existing migration decisions and fixture/report histories
remain authoritative for their own formats.

Source compatibility is distinct from binary ABI stability: this source-distributed package
does not promise drop-in prebuilt-binary replacement. Regenerate compiler/SDK-specific API
inventories and compile consumer examples when reviewing changes. The M6-01 inventory is
review evidence, not the frozen 1.0 contract.

Apple can change the on-device model independently of a package release. SDK version
numbers do not promise identical generated text, refusal behavior, tool selection or resource
usage across OS updates. Release notes must identify the SDK revision, toolchain/OS/model
context, fixture/protocol versions and whether evidence is synthetic, provisional or native.
Compare only compatible measurement populations; never present old measurements as a new run.

## Release review

The repository release checklist in `docs/release-checklist.md` records bump rationale,
public API changes, deprecation dates, migrations, platform requirements and validation.
Merging a PR does not create a tag or GitHub release; publication is a separate maintainer
step. This policy establishes no long-term-support branch or automatic backport guarantee.
