# Release review checklist

Use this when preparing a package release. Completing it does not itself authorize tagging
or publishing. The [versioning/deprecation policy](../Documentation/LocalAgentKitCore.docc/VersioningAndDeprecation.md)
is authoritative; all products share one version. No release is created by M6-02.

## Record the proposed release

- Proposed version and immutable source commit; preceding version or “first release”.
- Stable or prerelease, and intended publication date. Dates must reflect actual publication
  when checking a deprecation window; do not count PR or prerelease dates instead.
- Highest-impact change and patch/minor/major rationale across all products and documented CLI
  interfaces. For 0.y.z, breaking changes require a new minor and explicit migration notes.
- Supported deployment targets, Swift compiler/build SDK requirements and platform availability.
- If proposing 1.0.0, evidence that M6-03's API freeze and the remaining release gates are met.
  The M6-03 candidate freeze alone does not establish release readiness. Run both platform
  API checks and review differences under `API/README.md`; preserve released historical contracts.

## Review compatibility

- Generate fresh public symbol graphs and a portable inventory with
  `Scripts/public-api-inventory.py`; review against the previous released contract on supported
  toolchains/platforms. Do not overwrite the dated M6-01 review artifact as if it were new evidence.
- Check declarations, conformances, protocol requirements, enum cases, defaults, actor isolation,
  Sendable/async/throws constraints, minimum platforms and consumer source compatibility.
- Compile the plain-import consumer examples and relevant application targets. Run the applicable
  build, tests, offline, coverage, formatting, layering and strict DocC gates; link actual results.
- For deprecation, record affected names, replacement, first deprecated version/date, a subsequent
  stable minor that still contains it, earliest eligible removal date and proposed removal major.
  Keep old/new path tests during the window and verify rename diagnostics where supplied.
- Include before/after migration examples and any necessary persisted-data/export/report migration.
  Record read/write versions, backups, downgrade limits and failure behavior for incompatible data.
- A security exception to the normal notice window needs a written reason and appropriate advisory;
  incompatible public changes still require a major release from 1.0 onward.

## Record independent security review

- Use the [M6-06 handoff](security-audit/README.md) to agree scope and an immutable
  candidate with an independent reviewer. Record actual reviewer identity, report,
  findings, remediation/retests, residual risks and approved disclosure references.
- The handoff, internal tests and a blank report template are not external sign-off.
  Keep M6-06 open until the independent review and agreed closure requirements are met.
- Record M6-07 traffic-capture and M6-08 document-locality/export evidence separately;
  configuration declarations and process-local network denial do not prove those metrics.

## Prepare truthful release notes

Start with the [harness evidence template](release-notes-template.md); the
[unreleased snapshot](../RELEASE_NOTES.md) shows dated results and explicit
non-comparability. Preserve previous notes instead of overwriting their evidence.

- Separate compatible additions, fixes, deprecations, removals and breaking/default/platform changes.
- State whether APIs remain pre-1.0 or are in the frozen stable boundary; “experimental” is not a
  minor-release source-compatibility exception for a normal exported stable API.
- Link harness artifacts and OS/toolchain/fixture/protocol provenance, denominators and limitations.
  Label synthetic and provisional evidence. Record known guardrail/context/planner risks; do not
  claim native quality improved merely because source code or a package version changed.
- Link consumer migration instructions and the expected SDK/data/report version boundaries.
- Update installation and release-status guidance when a version is actually published; do not
  present a planned tag, completed milestone or draft release as an available package version.

## Publication is a separate step

After review and release authorization, publish the reviewed commit under an unused `X.Y.Z`
(or explicit prerelease) tag and prepare matching release notes. Never move a published tag or
replace its source. If a release is faulty, retain history and publish a correction with a notice.
No automated tagging, hosted release execution, LTS branch or backport promise is implied here.
