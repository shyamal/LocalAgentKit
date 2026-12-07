# API stability guarantee

LocalAgentKit's **1.0 library API candidate is frozen** under contract
`1.0-candidate-2026-12-07`. The package is still unreleased. Freezing the candidate does
not publish 1.0, pass the remaining production gates or promise native-model reliability.
Pin a reviewed commit until a versioned package is actually available.

## What the freeze protects

The current candidate covers the exported source interfaces of Core, Runtime, Providers,
Tools, SwiftUI and Testing, and the reserved AppIntents product identity. Public types,
members, protocol requirements/defaults, conformances, accessors, availability and manifest
product/platform/tools requirements have reviewed macOS and iOS baselines. The empty
AppIntents product offers no functional integration.

Compatible additions before release require an explicit candidate-baseline review.
An incompatible pre-release candidate revision requires a decision record, new contract
identity and migration notes, rather than silently replacing the old promise. Normal work
must preserve the frozen interface while performance, privacy, security and adoption gates
are completed. Main is development work; this change-control rule is not a blanket claim
that arbitrary commits are production-compatible.

## Guarantee when 1.0 is published

For a published stable package, supported client source using the documented public API
must continue compiling and retain its documented contracts across compatible
patch/minor upgrades on supported toolchains and platforms. Incompatible changes require
a major release. Ordinary removals also require the warning/migration window in
<doc:VersioningAndDeprecation>: at least one subsequent stable minor retaining the API and
90 days from first stable deprecation publication. Experimental-quality labels do not
waive those rules for an exported API in the stable boundary.

The guarantee includes source-level concurrency and availability contracts, not just names.
Changes to actor isolation, Sendable/async/throws constraints, enum switches, protocol
requirements or supported deployment/compiler/SDK floors need compatibility review.
A new overload or defaulted parameter is not automatically proven compatible merely
because it looks additive. No new requirement or deprecation is introduced by this article.

## Limits and responsibilities

This source package does not promise drop-in prebuilt binary compatibility, fixed ABI or
memory layout. Platform adapters intentionally expose some platform configuration types;
Apple's framework evolution is outside the SDK's control. Compiler/SDK changes require
fresh review when they change the captured interface. A manifest tools minimum is not
proof that every possible compiler/SDK pairing has been tested.

Documented runtime, CLI, storage and export/report contracts also follow the versioning
policy. Their compatibility requires tests, migrations and release review: compiler graphs
cannot establish behavioral, network, security or persisted-data safety. Internal/private
scheduler state, native schema/error bridges and nonlibrary harness source remain outside
the consumer library API boundary. The dated M6-01 inventory remains review evidence.

Generated answers, tool selection, refusals and resource usage can change with Apple's
on-device model and OS. API stability does not guarantee the same generated text, performance
or task-completion rate. The model-driven planner remains opt-in and unpromoted under
M5-03; its quality status is distinct from the compatibility of its exported interface.

## Enforce and maintain the contract

`Scripts/check-public-api.py` checks fresh macOS and iOS exports against
`API/1.0-candidate/`. It also checks compiler accessor metadata because a printed property
can obscure private setter access. CI flags additions, removals and captured signature,
conformance, availability, platform or tools changes for review; it never updates baselines.
It is an exact change detector, not an exhaustive compatibility prover or an approval system.

Review baseline changes with migration/bump rationale and consumer compilation evidence.
Do not regenerate snapshots just to suppress a failure. Use the repository's `API/README.md`
and release checklist for commands and review boundaries. No release tag, binary distribution,
backport commitment or completed external audit is implied by this freeze.
