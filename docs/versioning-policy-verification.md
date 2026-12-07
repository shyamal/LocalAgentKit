# M6-02 policy verification — 2026-12-07

The canonical policy is
[Versioning and deprecation](../Documentation/LocalAgentKitCore.docc/VersioningAndDeprecation.md).
Decision 0010 records the rationale. The release checklist and PR template make bump,
compatibility, migration and evidence review concrete without automating publication.

## Decisions recorded

- One package version/tag across library products and the executable.
- Patch compatibility and explicit breaking-minor migration notes before 1.0.
- Stable compatible additions/deprecations use a minor; incompatible changes use a major.
- Ordinary stable removal needs at least one subsequent stable minor retaining the member,
  at least 90 days from first stable deprecation publication, and a new major release.
- Explicit handling for Swift diagnostics, experimental-quality labels, source/ABI boundaries,
  minimum platforms/toolchains, CLI/data/report formats, security corrections and OS model drift.
- Immutable version tags and truthful release/harness provenance. No first version or release
  cadence is promised, and no API freeze, LTS branch or automatic backport program is introduced.

## Checks performed

- PR #97 was merged before this work; the branch starts from main's M6-01 review.
- Remote tag and GitHub release queries returned no versions on 2026-12-07. The installation
  instructions continue to say there is no versioned release yet.
- Checked the policy against the primary SemVer 2.0.0 specification and Swift's official
  attributes reference. The 90-day/subsequent-minor notice window is a project decision,
  not a claimed requirement of SemVer.
- Thirty local Markdown link targets in the README, contributor guidance, policy, release
  checklist, decision and PR template existed. The template uses absolute GitHub paths so
  its links retain repository context when copied into a PR description.
- Extracted the exact Swift example and typechecked it with Swift 6. Calling its hypothetical
  deprecated wrapper produced the expected deprecation/clear() diagnostic. No SDK declaration
  was annotated or newly deprecated.
- Strict DocC build and route checks passed: six modules, 10,508 internal references.
- Whitespace checks passed. No Swift source, package manifest, library API, data format or
  runtime behavior changed. Library tests and performance/device measurements were not rerun
  for this documentation-only task.

These checks verify the policy documentation and example, not a published release or a
1.0 stability guarantee. M6-03 and the remaining production release gates remain open.
