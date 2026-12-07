# Independent security review report template

**Template only — not an audit report or security sign-off.** Every blank or unchecked
item is unassessed, not “no findings.” Keep sensitive completed reports private.

## Engagement and candidate

- Reviewer name/organization, independence and relationship to project:
- Maintainer authorization, agreed scope and permitted targets/actions:
- Reviewed immutable commit and scope delta from candidate.json, if any:
- Review dates, operating systems, devices (model only), toolchains and build configuration:
- In-scope SDK products, tools/providers, host app configurations and dependency graph:
- Exclusions, reasons, environmental limitations and required follow-up:

## Threat coverage

For each A1–A8 item in the [handoff](README.md), record tested/partial/not-tested,
source files, attempted cases, command/reproduction IDs, expected and observed outcomes,
and evidence references. Distinguish maintainer tests from reviewer-authored attempts.

| Area | Assessment status | Method / evidence | Untested boundary / limitation |
|---|---|---|---|
| A1 injection / unauthorized actions | Not assessed | | |
| A2 approval identity / races | Not assessed | | |
| A3 offline / leakage | Not assessed | | |
| A4 malicious / oversized input | Not assessed | | |
| A5 persistence / isolation | Not assessed | | |
| A6 audit / telemetry / export | Not assessed | | |
| A7 loops / cancellation / deadlines | Not assessed | | |
| A8 integration / supply chain | Not assessed | | |

## Finding (repeat per issue)

- Private finding ID, title and observed/hypothesized status:
- Affected commit, module/configuration and trust boundary:
- Preconditions and attacker control; impact and severity rationale:
- Minimal synthetic reproduction, exact command and expected versus actual result:
- Evidence location/hash, collection scope and redaction notes:
- Suggested remediation and maintainer decision/owner:
- Fix commit, reviewer retest date/method/result and remaining limitations:
- Disclosure plan and approval, if applicable:

Do not include user documents, authentication secrets, provisioning profiles or personal device
identifiers. Describe any skipped test honestly. A timeout or absent audit entry alone does not
prove an operation never executed.

## Final disposition

- Reviewed scope and candidate, unresolved findings and accepted-risk authority/rationale:
- Critical/high finding closure or explicit release blockers:
- Retest coverage, scope deltas and unassessed configurations:
- M6-07 traffic-capture evidence and limitations, or explicitly still open:
- M6-08 document-locality/export evidence and limitations, or explicitly still open:
- Attributable reviewer conclusion, date and approved public-summary location:

A reviewer report does not publish a release. The maintainer separately records the release
review decision and remaining gates under [the release checklist](../release-checklist.md).
