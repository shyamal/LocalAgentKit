# 0011 — Freeze the 1.0 source API candidate

Date: 2026-12-07

Status: accepted candidate freeze (M6-03), not a published 1.0 release.

## Decision

Freeze the seven-product library source boundary under contract
`1.0-candidate-2026-12-07`. Preserve separate arm64 macOS/iOS baselines, manifest
product/platform/tools requirements, compiler declarations and actual public accessors.
Use a read-only CI comparison against freshly compiled modules; additions also require
review. Local recording is explicit and unavailable in CI.

The [stability guarantee](../../Documentation/LocalAgentKitCore.docc/APIStability.md)
defines the normative boundary; [API/README.md](../../API/README.md) documents the check,
compiler limitations, candidate revision procedure and exclusions. Decision 0010 governs
stable version/deprecation rules once versions are released.

## Reasons and consequences

The M6-01 review and M6-02 policy made retention/version decisions explicit but did not
freeze anything. A concrete contract and CI diff make accidental API churn visible.
Separate platform captures avoid assuming identical exposure on every target. Additional
API-digester evidence is necessary because symbol graphs can show nonpublic setters as
`get set`; comparing printed declarations alone would miss access-level changes.

The new extraction mode records 1,173 declaration records on each platform; the prior
review's additional extension-container record is not a removed SDK declaration. Source
file moves and provenance-only changes do not imply an API change. Compiler/SDK interface
drift still requires review, rather than a silent bypass or an automatic break verdict.

A passing check does not prove source compatibility, ABI compatibility, runtime correctness,
permission enforcement, wire/storage compatibility or model quality. Existing consumer,
behavioral, privacy and release checks remain necessary. Compatible candidate additions
can be reviewed; incompatible revisions need a new decision/identity and migration notes.
A released historical contract must not be overwritten as if it had never existed.

This decision does not publish a tag or release, change deployment requirements, implement
AppIntents, promote model-driven planning or satisfy the outstanding production gates.
