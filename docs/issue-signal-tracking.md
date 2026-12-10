# Refusal and context-limit issue signals (M6-16 / M14)

M14 uses issue/question volume as an early warning for guardrail-refusal and
context-limit problems. The [reviewed ledger](adoption/issue-signals.json) and
[offline reporter](../Scripts/issue_signals.py) make those observations explicit.
They do not scrape GitHub, inspect user prompts, collect SDK telemetry, contact
reporters or change repository labels/settings.

**Initial status:** no issue inventory or review cutoff is recorded. The report
therefore has zero recorded reviewed threads, `reviewCoverage: unrecorded`,
`populationVolume: null` and `censusVerified: false`. That is not evidence that
users have no failures or that no reports exist. No historical issue census was
performed for this task.

## Intake and classification

Use the [model-behavior issue template](../.github/ISSUE_TEMPLATE/model-behavior.md)
for a minimal redacted reproduction and environment. Review public issues and,
where available, discussions manually. No automated labels are installed. Preserve
uncertainty rather than classifying by substring alone:

- `guardrail-refusal`: reviewed evidence of a policy refusal, including a typed
  refusal or a clearly reviewed soft refusal. This is not every generic error or
  incomplete answer. Offer a non-agentic path; refusals are terminal.
- `context-limit`: reviewed context-window/budget failure. Iteration limits,
  repeated-tool loops, generic model unavailability and empty search results are
  separate symptoms; do not count them as context overflow without evidence.
- A thread may concern both categories. Empty `categories` means reviewed outside
  these signals; `reviewedOn: null` means pending classification.

Review is a classification decision, not proof of reproduction, causality or a
confirmed SDK defect. Missing OS/model information and unresolved causes remain
in the source thread. Avoid committing prompts/transcripts, personal documents,
contact details or private reports into the ledger. Security reports follow the
repository's security guidance rather than this public behavior template.

## Record one canonical row per thread

The ledger uses schema version 1, repository `shyamal/LocalAgentKit`, optional
`reviewedThrough` ISO date and a `threads` list. Each row requires:

| Field | Meaning |
|---|---|
| `source` | Canonical public `https://github.com/shyamal/LocalAgentKit/issues/N` or `/discussions/N` URL, without query/fragment |
| `createdOn` | Actual thread-opened ISO date, used for window selection |
| `reviewedOn` | Current classification review date, or null while pending; not before creation |
| `categories` | Unique list drawn from `guardrail-refusal` and `context-limit`, or empty |
| `state` | Current recorded `open`, `closed` or `unknown`; closing does not remove volume |
| `duplicateOf` | Canonical parent URL present in the same ledger, or null |

Record duplicate relationships only after review. Duplicate chains must resolve
without cycles. Keep source IDs stable and update a row rather than adding the
same source twice. A new discussion and an issue are two raw threads even when
linked as duplicates. Do not add fake examples to the live ledger; tests use
isolated synthetic rows. Do not export private support conversations just to make
this repository-only metric look complete.

`reviewedThrough` records a maintainer-declared review cutoff, not a completeness
attestation. Describe search/review scope and omissions in the ledger-update PR.
Human review must verify dates, classification, duplicate relationships and state;
the helper validates data shape/consistency, not remote facts.

## Report a bounded observation

From the repository root:

```bash
python3 Scripts/issue_signals.py docs/adoption/issue-signals.json \
  --since 2026-12-01 --until 2026-12-10
# Optional fresh local report; never overwritten:
python3 Scripts/issue_signals.py docs/adoption/issue-signals.json \
  --since 2026-12-01 --until 2026-12-10 --output /tmp/lak-issue-observation-new.json
```

The half-open interval includes creation on December 1 through December 9,
excluding December 10. Choose the appropriate dates for a later run. Exit 0 means
a structurally valid observation, including unknown coverage, not a healthy SDK.
Invalid data or output I/O returns exit 2. Schema 1 reports the ledger SHA-256,
window, review coverage, counts, pending/excluded rows and source links.

- `observedThreadCount` counts reviewed in-scope threads once each, including
  duplicate and closed threads. It is a ledger observation, not total user issues.
- `observedCategoryCounts` can overlap; their sum can exceed the unique total.
- `nonDuplicateCategoryCounts` excludes rows marked as duplicates. It is not a
  verified count of distinct incidents, affected users or root causes.
- `currentRecordedStates` and reviews reflect the current ledger snapshot, not
  historical state at the requested window end. This is not an event-history store.
- Pending and reviewed-out-of-scope rows remain visible separately. Threads outside
  the creation-date interval do not contribute to this window.

## Triage and trend review

Review newly classified reports regularly and before a release or OS upgrade.
Use equal-length completed creation-date windows, retain both ledger/report hashes,
and disclose changing review coverage, duplicate handling and intake channels.
An increase is a reason to inspect reproducers and [harness evidence](evaluation-harness.md),
not proof of an OS regression. Changed classifications can change old-window
counts; preserve dated snapshots rather than silently presenting them as original.

Do not compute failure prevalence without a usage denominator, pool scripted and
native findings, or turn an empty ledger into a success rate. No automatic alert
threshold is established by this task. Maintainers decide whether a signal needs
reproduction, a targeted harness run, a UX fallback, documentation or a tracked
fix; link that decision back to the public thread.

This implements local tracking, not a historical census, support system, actual
failure-rate baseline or release approval. Independent developer, security,
network/delegation and document-locality gates remain open.
