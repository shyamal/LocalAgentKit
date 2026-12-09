# Community-contribution tracking (M6-15 / M13)

M13 asks how many community-contributed tools or model providers arrive in the
first two quarters after launch. The checked-in
[reviewed ledger](adoption/community-contributions.json) and
[offline helper](../Scripts/community_metrics.py) make that observation explicit.
They do not scrape GitHub, identify people, send telemetry or establish a census.

**Current status:** launch and review-through dates are unrecorded; the ledger is
empty. The report therefore says `not-started`, with `observedCounts: null`.
This is not a claim that the project has zero community contributions. No review
of all historical PRs or external integrations has been performed for this task.

## Counting policy

- Count distinct capabilities, not commits, PRs, contributors or subsequent fixes.
  Two new capabilities in one PR may count twice; a capability's stable ID must
  appear only once, including renamed/reworked versions of the same capability.
- Scope the initial ledger to merged, maintainer-reviewed contributions to
  `shyamal/LocalAgentKit`, evidenced by a public repository PR. External packages,
  forks and unpublished integrations are not covered; this is a repository subset
  of ecosystem adoption, not an exhaustive M13 total.
- Count new `tool` or `model-provider` capabilities contributed by confirmed
  community participants. Other provider types can be recorded as `other` but do
  not inflate the PRD's model-provider count. Tests/docs/fixes alone are not new
  capabilities.
- Maintainer, bot, unknown-affiliation and pending/unreviewed entries do not count.
  GitHub author association, a PR label or a familiar-looking username alone is
  not affiliation review. Record the evidence in the linked PR review; do not
  infer employer or personal details.
- Use actual merged dates and the first public launch release's date/evidence.
  “Two quarters” is operationally defined here as six calendar months from launch,
  with a half-open interval `[launch, launch + 6 calendar months)`. Clamp month-end
  dates to the last valid day. This is not two fiscal or calendar-quarter buckets.
- Cap observation at explicit `--as-of`; later merges are excluded. Never silently
  move the launch date to improve counts. Discuss policy changes before rewriting
  an established measurement window, and retain dated reports.

## Maintain the ledger

Before launch, leave `launch: null`. After an actual public release, propose a
reviewed change such as:

```json
"launch": {
  "date": "YYYY-MM-DD",
  "evidence": "https://github.com/shyamal/LocalAgentKit/releases/tag/ACTUAL_TAG"
}
```

The placeholders above are not valid measurement data. Do not invent a release
to activate this metric. `reviewedThrough` is a nullable ISO date describing the
maintainer's documented review cutoff; even when set, the helper does not verify
completeness. State the review scope and unresolved PRs in the accompanying PR.

For a contribution, append an entry with these fields:

| Field | Meaning |
|---|---|
| `id` | Stable capability identity, for example a module-qualified type name |
| `kind` | `tool`, `model-provider` or `other` |
| `affiliation` | Reviewed `community`, `maintainer`, `bot`, or unresolved `unknown` |
| `reviewed` | Boolean; true only after a maintainer checks evidence and scope |
| `pullRequest` | Exact public PR link in this repository, optionally a review fragment |
| `mergedOn` | Actual ISO merge date, or null while not merged |

Do not add sample rows to the real ledger. Automated tests use separate synthetic
fixtures. Existing maintainer implementations are not reclassified as community
work. Contribution credit and licensing remain in the normal public PR history;
this ledger needs no names, email addresses or private participant profiles.
Affiliation and dates are human-reviewed declarations, not machine-attested facts.

## Produce a dated local observation

From the repository root:

```bash
python3 Scripts/community_metrics.py docs/adoption/community-contributions.json \
  --as-of 2026-12-09
# Optional fresh local output, never overwritten:
python3 Scripts/community_metrics.py docs/adoption/community-contributions.json \
  --as-of 2026-12-09 --output /tmp/lak-community-observation-new.json
```

Use the actual observation date for a later run. Exit 0 means a valid report,
including not-started/unknown status; it does not mean adoption success. Exit 2
means invalid evidence or I/O failure. The helper rejects malformed dates,
unknown schema/repository/kinds, missing evidence fields and duplicate capability
IDs. It does not contact GitHub to verify PR status, launch publication or authors.

Report schema 1 retains the ledger SHA-256, window boundaries/status, review
cutoff, observed per-kind/total counts and explicit exclusion reasons.
`censusVerified` is always false. An empty launched ledger means zero **recorded
eligible observations**, not zero community activity. A complete time window also
does not mean complete evidence coverage. No growth/adoption target is certified.

## Review and publication

Update the ledger through normal code review when an eligible capability merges;
retain pending/unknown records or explain omissions. Review dates/provenance before
including a snapshot in [release notes](../RELEASE_NOTES.md), and disclose missing
coverage. Run `python3 -m unittest discover -s Scripts/tests -p 'test_*.py'`.

This closes tracking instrumentation, not the post-launch observation period.
No launch date, real community adoption baseline or independent developer outcome
is established. M12 feedback and M14 issue signals are separate metrics; security,
network and document-locality release gates remain open.
