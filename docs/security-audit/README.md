# External security audit handoff — M6-06

Status: **prepared for engagement; external audit not started** (2026-12-07).
No independent reviewer is assigned and no external report, finding disposition or
security sign-off exists. This package is maintainer-prepared evidence, not an audit.
M6-06 remains open. No auditor has been contacted or user data shared.

The [PRD threat model](../../LocalAgentKit-PRD-v0.2.md#19-security-threat-model)
and [privacy model](../../LocalAgentKit-PRD-v0.2.md#20-privacy-model) define the source
requirements. The engagement plan and acceptance criteria below are proposals for
the maintainer and independent reviewer to agree; they are not new SDK guarantees.

## Candidate and deliverables

Review the immutable source commit in [candidate.json](candidate.json), including
all SDK products, built-in tools/providers and host integration paths. This is an
unreleased candidate, not a tagged 1.0 release. The candidate is main after M6-05;
this handoff adds documentation only. Record any later source changes as explicit
scope deltas requiring reviewer triage/retest; do not silently move the candidate.

The reviewer should deliver:

1. Their identity/organization, relationship to the project and independence statement,
   agreed authorization, candidate commit, dates, platform/toolchain and included targets.
2. Threat-model and source review plus attempted exploit tests, with each area marked
   tested, partially tested or not tested. State OS/service and host-app limitations.
3. Findings with impact, preconditions, reproducible synthetic proof, affected boundary,
   severity rationale and remediation guidance. Separate observed bypasses from hypotheses.
4. Remediation/retest results, explicit unresolved risks and a signed or attributable
   final report. An empty findings list without coverage/methodology is not sign-off.

Use [report-template.md](report-template.md). Sensitive findings belong in the
[private reporting channel](../../SECURITY.md), not a public PR or issue. Public
summaries should omit exploit details until the maintainer approves disclosure.
Do not put tokens, signing profiles, device identifiers or personal documents in evidence.

## Trust boundaries and review map

Untrusted content includes user documents, retrieved text, OCR/transcripts, model
output and tool results. Hosts supply executable tools/providers, gates, storage
locations and UI. Source-level contracts do not sandbox that executable code.
Host responsibilities and custom integrations must be reviewed explicitly rather
than excluded to make an offline or privacy claim appear satisfied.

| ID / threat | Entry and asset | Claimed control / source | Existing evidence and reviewer challenge |
|---|---|---|---|
| A1: injection / unauthorized actions | RAG, documents, OCR/audio -> model -> write tool | [ToolExecutor](../../Sources/LocalAgentKitRuntime/ToolExecutor.swift), [PermissionManager](../../Sources/LocalAgentKitRuntime/Security/PermissionManager.swift), [ToolPermission](../../Sources/LocalAgentKitCore/Tools/ToolPermission.swift) validate then authorize before execution | [PromptInjectionDefenseTests](../../Tests/LocalAgentKitRuntimeTests/PromptInjectionDefenseTests.swift), [MultimodalInputTests](../../Tests/LocalAgentKitRuntimeTests/MultimodalInputTests.swift). Attack with schema-valid harmful calls after injection; verify denied/cancelled writes never start. Structured output is not injection prevention. |
| A2: approval confusion / races | Pending call IDs, host approval sheet, batch calls | [HumanInputBroker](../../Sources/LocalAgentKitRuntime/HumanInputBroker.swift), [AgentRuntime](../../Sources/LocalAgentKitRuntime/AgentRuntime.swift), [AgentViewModel](../../Sources/LocalAgentKitSwiftUI/AgentViewModel.swift), [confirmation sheet](../../Sources/LocalAgentKitSwiftUI/PermissionConfirmationSheet.swift) | [AgentRuntimeTests](../../Tests/LocalAgentKitRuntimeTests/AgentRuntimeTests.swift), [ParallelToolTests](../../Tests/LocalAgentKitRuntimeTests/ParallelToolTests.swift), [ToolExecutorTests](../../Tests/LocalAgentKitRuntimeTests/ToolExecutorTests.swift). Try stale/wrong/duplicate IDs, cancellation while awaiting approval, concurrent runs and mutable tool sources. Review what action/arguments the human actually sees. |
| A3: leakage / offline boundary | Models, memory, embeddings, tools, instrumentation, file providers | [NetworkPolicyGuard](../../Sources/LocalAgentKitRuntime/Security/NetworkPolicyGuard.swift), [AgentConfiguration](../../Sources/LocalAgentKitCore/Agent/AgentConfiguration.swift), [FileVectorStore](../../Sources/LocalAgentKitProviders/FileVectorStore/FileVectorStore.swift) | [NetworkPolicyGuardTests](../../Tests/LocalAgentKitRuntimeTests/NetworkPolicyGuardTests.swift), [offline script](../../Scripts/check-offline-tests.sh). Trace unguarded integration paths, custom tools/nested providers, dishonest declarations and provider-backed file I/O; M6-07 packet-capture proof is still open. |
| A4: malicious / oversized inputs | PDF/file decoding, structured input and extraction | [PDFDocumentLoader](../../Sources/LocalAgentKitTools/RAG/PDFDocumentLoader.swift), [DocumentFileReader](../../Sources/LocalAgentKitTools/RAG/DocumentFileReader.swift), [InputPreprocessor](../../Sources/LocalAgentKitRuntime/InputPreprocessor.swift), [IngestionJob](../../Sources/LocalAgentKitRuntime/IngestionJob.swift) | [PDFDocumentLoaderTests](../../Tests/LocalAgentKitToolsTests/PDFDocumentLoaderTests.swift), [MultimodalInputTests](../../Tests/LocalAgentKitRuntimeTests/MultimodalInputTests.swift), [IngestionJobTests](../../Tests/LocalAgentKitRuntimeTests/IngestionJobTests.swift). Probe malformed/locked/huge inputs, structured-size amplification, nonregular files and path/symlink races within an authorized fixture directory. Limits do not bound PDFKit's internal allocations. |
| A5: persistence / cross-session disclosure | Conversation, semantic/episodic memory, notes, vector files | [ConversationMemory](../../Sources/LocalAgentKitRuntime/ConversationMemory.swift), [SwiftDataConversationStore](../../Sources/LocalAgentKitProviders/SwiftDataConversationStore/SwiftDataConversationStore.swift), [SwiftDataMemoryStore](../../Sources/LocalAgentKitProviders/SwiftDataMemoryStore/SwiftDataMemoryStore.swift), [NoteStore](../../Sources/LocalAgentKitTools/Notes/NoteStore.swift) | [ConversationPersistenceTests](../../Tests/LocalAgentKitRuntimeTests/ConversationPersistenceTests.swift), [ConversationMigrationTests](../../Tests/LocalAgentKitProvidersTests/ConversationMigrationTests.swift), [FileVectorStoreTests](../../Tests/LocalAgentKitProvidersTests/FileVectorStoreTests.swift), [NotesCapabilityTests](../../Tests/LocalAgentKitToolsTests/NotesCapabilityTests.swift). Check account/session isolation, corrupt files/migrations, failed writes, retention, backup/export paths and multiple writers. Hosts own store placement and protection. |
| A6: leakage through logs / exports | Raw arguments, errors, audit snapshots, telemetry | [audit retention decision](../decisions/0008-audit-retention-and-export.md), [OSLogRuntimeInstrumentation](../../Sources/LocalAgentKitProviders/Diagnostics/OSLogRuntimeInstrumentation.swift) | [AuditExportTests](../../Tests/LocalAgentKitRuntimeTests/AuditExportTests.swift), [AuditLoggerTests](../../Tests/LocalAgentKitRuntimeTests/AuditLoggerTests.swift), [instrumentation tests](../../Tests/LocalAgentKitProvidersTests/OSLogRuntimeInstrumentationTests.swift). Inspect normal and failure paths for synthetic canaries; compare default metadata-only versus explicit argument export. Audit signatures are not redaction or cryptographic integrity. |
| A7: loops / resource abuse / late side effects | Run/model deadlines, repeated tools, parallel cancellation | [Deadline](../../Sources/LocalAgentKitRuntime/Deadline.swift), [ToolExecutor](../../Sources/LocalAgentKitRuntime/ToolExecutor.swift), [loop evidence](../loop-detection-verification.md) | [ParallelToolTests](../../Tests/LocalAgentKitRuntimeTests/ParallelToolTests.swift), [ContextBudgeterTests](../../Tests/LocalAgentKitRuntimeTests/ContextBudgeterTests.swift), [MultimodalCancellationTests](../../Tests/LocalAgentKitRuntimeTests/MultimodalCancellationTests.swift). Test deadline expiry after approval, noncooperative operations and partial commits; timeout is not rollback. Period-four and unknown paraphrase detection are not promised by the default detector. |
| A8: integration / supply chain | Platform services, dependencies, demo setup/export code | [manifest](../../Package.swift), [resolved development dependency](../../Package.resolved), [API freeze](../../API/README.md), [demo](../../Examples/LocalAgentDemo/README.md) | Inspect actual target dependency reachability, shipped entitlements, asset acquisition, cloud document pickers, microphone/camera authorization, temporary-file cleanup and host export destinations. Include SDK host bridges; the empty AppIntents product is not a completed integration. |

## Boundaries to resolve, not assume away

- The permission gate approves an operation, not the truth or necessity of its model-generated
  content. `.none`/`.readOnly` do not prompt. Review their scope and the consequences of reading
  sensitive data into model output as well as writes. App-supplied gates are trusted decisions;
  automatic approvals in synthetic probes are not evidence of real human consent.
- `NetworkPolicyGuard` checks declared network requirements for selected components at
  construction. It is not a runtime firewall. Follow tools, vector stores, sources and nested
  components separately; report any mismatch between the public offline claim and its actual
  enforcement boundary. A file URL can refer to cloud/provider-backed storage.
- The network-denied unit test script covers the test process and children; it is not traffic
  capture and does not constrain pre-existing OS services. Native model/asset setup, file-provider
  activity and explicitly network-capable host configuration require separate evidence.
- Audit retention is bounded in memory; default export omits arguments, but retained signatures
  can contain raw sensitive values. Logs are not exhaustive, durable or tamper evident, and a
  missing record does not prove no side effect. Account/session separation is host-owned.
- Cancellation/deadlines may abandon work that does not cooperate. Completed side effects cannot
  be undone automatically. File encryption, OS service internals, backups and cloud sync are not
  certified by a local-path check or a unit test.
- M6-07 (zero-traffic capture) and M6-08 (document locality/export proof) remain separate open
  gates. The reviewer must call out untested dependencies on those claims, not inherit a pass.

## Suggested execution protocol

Agree scope and authorization with the maintainer before external testing. Start from the pinned
candidate in a separate checkout and a dedicated synthetic-data app/container. Build/dependency
resolution and native asset preparation are separate from offline observation. No production
accounts, real documents, calendar mutation or unrelated app-container export are needed.

Run baseline checks, retaining exact commands, exit statuses and test denominators:

```bash
swift build
swift test
bash Scripts/check-offline-tests.sh
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
bash Scripts/check-layering.sh
```

A focused starting point exercises actual runtime/executor controls with scripted models:

```bash
swift test --filter 'PromptInjectionDefenseTests|PermissionManagerTests|ToolExecutorTests|PermissionSuspensionTests|AgentRuntimeNetworkPolicyTests|NetworkPolicyGuardTests|ParallelToolTests|AuditExportTests|MultimodalInputTests'
```

These tests neither establish external independence nor prove resistance to every attack.
Add reviewer-authored adversarial cases; record attempts and failures, not only passing controls.
Use unique canaries in synthetic document/argument data, and inspect authorized outputs, stores,
logs and explicit exports. Report capture interfaces, process attribution, time windows and blind
spots for any network observation. Never equate “no app-process sockets” with no OS-service traffic.

Native checks need an agreed physical device/OS configuration and any necessary human permission
UI actions. Receipt, voice, PDF and resource probes use different assumptions; identify which
app/configuration was tested. A RAM-only fixture save is not a persistent-store or UI audit.

## Proposed closure and release disposition

M6-06 must not be checked off merely because this packet or an internal review is complete.
Suggested closure requires an attributable independent report on the agreed candidate, a complete
scope/coverage record, finding dispositions and reviewer retests for fixes. Recommended release
threshold: no unresolved critical/high-impact boundary bypass; any accepted residual risk needs
explicit maintainer rationale. Agree severity and acceptance authority with the reviewer before
engagement. This proposal does not itself authorize release or accept any vulnerability.

Document untested areas and the still-open M6-07/M6-08 gates in the final disposition. Retain
private findings privately; link only an approved sanitized summary from a public release review.
A later code change needs an explicit scope delta even if API snapshots remain identical.
