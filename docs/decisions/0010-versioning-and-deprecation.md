# 0010 — Shared package versioning and explicit deprecation notice

Date: 2026-12-07

Status: accepted policy (M6-02); API freeze and release publication remain separate.

## Decision

Adopt Semantic Versioning 2.0.0 for the package, with one version/tag across all library
products and the evaluation executable. Before 1.0, compatible fixes use patches and
breaking changes use a new minor with migration notes. Stable incompatible changes
require a major; new stable deprecations require a minor.

Ordinary stable removals require a replacement/migration explanation, a warning period
covering at least one subsequent stable minor and at least 90 calendar days from first
stable publication, and a major release. A documented urgent security exception may
shorten notice but cannot conceal an incompatible change in a stable patch. Experimental
quality labels do not waive compatibility rules for a stable exported API.

The [canonical policy](../../Documentation/LocalAgentKitCore.docc/VersioningAndDeprecation.md)
defines scope, Swift diagnostics, immutable tags, schema boundaries and OS model drift.
The [release checklist](../release-checklist.md) captures the review evidence.

## Reasoning and consequences

A shared source package cannot communicate competing version promises for interdependent
products through one SwiftPM dependency. An explicit pre-1.0 minor boundary gives early
users a migration signal without claiming a freeze. The stable notice window gives
consumers a migration opportunity without promising a fixed release cadence or LTS support.

Package versions, OS availability, persistent schemas and evaluation protocols are distinct
boundaries. Keeping them separate avoids treating an SDK version as proof of identical model
behavior or assuming that a package upgrade makes stored data backward-compatible.

This decision does not publish any version, deprecate a current declaration, set a first
release number or complete M6-03. The M6-01 cleanup remains a documented pre-freeze change.

## References

- [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
- [Swift declaration attributes](https://docs.swift.org/swift-book/documentation/the-swift-programming-language/attributes/#available)
