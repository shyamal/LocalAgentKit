# Document-locality verification — M6-08 / M11

Status: **selected SDK dataflow boundaries verified with synthetic canaries;
full M11 not verified**. An additional opt-in native Mac canary now passes
with real NaturalLanguage embeddings and FoundationModelProvider (see below).
M6-07 remains open as requested. These checks do not
replace traffic capture, OS-service attribution, independent security review or
physical host-app privacy acceptance. No real user documents are read or exported.

## Scope and observed flow

The six default dataflow checks import the existing SDK as a consumer, without
changing public APIs, defaults or library sources. Each test uses a fresh private
mode-0700 temporary fixture directory and a random ASCII canary. Real local vector,
SwiftData conversation and note stores are used. The embedding/model callbacks and
permission decisions are local recording test actors, not native inference or a
human approval UI. Models return fixed test answers so the boundary is deterministic.

```mermaid
flowchart LR
  A[Synthetic local text file] --> B[Loader and ingestion]
  B --> C[Local vector snapshot]
  C --> D[Document search]
  D --> E[Tool result and events]
  E --> F[Model request]
  F --> G[Answer and conversation memory]
  G -->|explicit checkpoint| H[SwiftData conversation store]
```

| Check | Evidence | Boundary it does not prove |
|---|---|---|
| Canary ingestion, retrieval and response | Real FileVectorStore stores/reopens the passage; recording embedding/model, tool event and conversation memory receive the canary. Original source bytes are unchanged during the run. | Content is copied into model requests/events by design; trusted providers, consumers and native services are not isolated by this test. |
| Denied note save | Real CreateNoteTool through AgentRuntime is denied; fixture files are unchanged, no sensitive execution entry is created and no model call occurs. | The approval UI/gate is programmatic. Direct calls to tool implementations bypass runtime authorization by design. |
| Approved save and argument export | NoteStore persists the body. Default audit bytes omit the canary; explicit includeArguments returns it. Neither export call changes the fixture inventory. A separate host file-write action creates the export. | Audit argument export is not a general document-export consent UI, nor proof that all logs/exports redact all content. |
| Explicit conversation checkpoint | recordTurn alone creates no checkpoint record; checkpoint persists the canary. Reset clears RAM but leaves the checkpoint; delete removes the logical checkpoint. | Logical deletion does not establish physical erasure, removal from WAL/backups or deletion of other derived copies. |
| Declared remote component admission | .never rejects a network-declaring model and conversation backend with the exact component error before their callbacks receive a request. | Component declarations are trusted contracts, not a firewall. This does not test dishonest providers or transitive custom-tool I/O. |
| Non-file storage URL admission | FileVectorStore, SwiftDataConversationStore and NoteStore reject synthetic https URLs before opening them. | A file URL can still use provider-backed, network-mounted, synced or backed-up storage. |

Deleting the source file after ingestion does not delete the explicitly persisted
vector passage: the reopened snapshot still contains the canary. Document locality
is not single-copy storage or automatic deletion. A host must account for derived
vectors, memory, answers, notes, event consumers and audit arguments as content.

## Export semantics and ownership

The audit export API returns bytes; it does not choose a destination, write a file
or upload. Argument inclusion requires an explicit API option. That option is a
host decision, not evidence of informed end-user consent. Similarly, configuring a
network-capable model/storage backend is a host boundary; the SDK cannot contain
arbitrary code supplied by its host. Default export can still contain identifying
metadata even when arguments are omitted. See [audit retention/export decision](../../docs/decisions/0008-audit-retention-and-export.md).

The source configures [SwiftData conversation storage](../../Sources/LocalAgentKitProviders/SwiftDataConversationStore/SwiftDataConversationStore.swift)
with cloudKitDatabase .none. That source setting is useful evidence, not proof
about OS backups, shared containers or other app code. File-based stores likewise
delegate authorization, volume placement, protection and single-writer ownership
to the host. Fixture inventories observe only the fixture tree; they are not a
whole-filesystem write trace. Fixtures are cleaned up, without a secure-erasure claim.

## Reproduce

```bash
swift test --package-path Benchmarks/DocumentLocality
swift test --package-path Benchmarks/DocumentLocality --sanitize=thread
xcrun swift-format lint --configuration .swift-format --strict --recursive \
  Benchmarks/DocumentLocality/Tests Benchmarks/DocumentLocality/Package.swift
```

After a normal build, the same six checks can run with test-process socket
networking denied on macOS:

```bash
/usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network*)' \
  /usr/bin/env -u LOCALAGENTKIT_DEVICE_TESTS swift test \
  --package-path Benchmarks/DocumentLocality --disable-sandbox --skip-build
```

This denial covers the test process/children, not existing OS services, and cannot
prove zero attempted requests. The native model is not called. CI is configured
to run these consumer-side tests without model assets or capture privileges;
hosted CI has not been observed. No SwiftData network or backup behavior is
certified merely because these tests pass. Tests use macOS real stores; no physical
iPhone lifecycle or file-picker/privacy UI check was performed for this task.

## Opt-in native document canary (2026-12-14)

`NativeCanaryTests` uses a new private synthetic text fixture and random canary,
real `NLEmbeddingProvider`, a persisted/reopened `FileVectorStore`, one explicit
read-only search step and one bounded native answer request. A forwarding wrapper
records only whether token-counting and generation inputs contain the canary;
it does not replace native generation or save raw requests/answers in the report.
The canary reaches the generation boundary, completed native text reaches RAM
conversation memory, source bytes remain unchanged, and the persisted vector
copy survives explicit source deletion. This confirms the need to account for
derived copies, not just the original file.

```bash
# Requires supported Mac, local model and embedding assets; intentionally opt-in.
LOCALAGENTKIT_NATIVE_LOCALITY_TESTS=1 swift test \
  --package-path Benchmarks/DocumentLocality --filter NativeCanaryTests
```

The check passed normally and with test-process sockets denied on macOS 27.2.1
(26B131), Xcode 27.2 (27B52). Provider malformed-output retries and planner repairs
are disabled; a refusal/unavailable model is a real failed opt-in check, not
a synthetic fallback. Embedding dimensions come from the active local adapter;
no sentence-versus-word fallback identity or quality claim is inferred.
The default suite now registers seven functions, with this native function skipped
unless explicitly enabled. Six asset-free checks also pass under Thread Sanitizer;
the native run was not instrumented with Thread Sanitizer.

No packet capture, OS-service attribution, whole-filesystem tracing, native export
UI, physical iPhone acceptance, persistent native conversation checkpoint or
secure-erasure guarantee is added. Socket denial does not cover existing OS
services or prove zero attempted requests. Native answer correctness is not scored.
No export folder in the fixture is only a fixture-tree observation.
See [native verification](native-verification-2026-12-14.json); the older
`verification.json` remains the dated recording-provider evidence.

## Native checkpoint and restore (2026-12-16)

The same opt-in check now takes the real completed answer through an explicit
`ConversationMemory.checkpoint` into a private fixture's file-backed
`SwiftDataConversationStore`. Before checkpointing, the conversation ID has no
stored record. After checkpoint, RAM reset and a separate store instance reopen,
restoring that ID exactly reproduces the completed history and native answer.
A different conversation ID has no record and restores empty. Logical deletion
then makes the original ID restore empty too. Generation remains at one call
throughout; restore does not invoke another run or resume an action.

This extended flow passes normally and with test-process sockets denied on
macOS 27.2.1 (26B131), Xcode 27.3 (27C47). The default suite still runs its six
asset-free checks and skips the native function. All 179 Python tests, strict
standalone Swift format and layering checks pass. Native/checkpoint correctness
is observed in a single process with a new store instance, not a killed/restarted
app or a physical phone. No new Thread Sanitizer or root SDK/coverage run is
claimed for this standalone-test extension.

Conversation-ID separation is record addressing, not OS-account authentication.
The test explicitly chooses to persist data; it does not implement an end-user
checkpoint/export consent UI. Deleting the logical checkpoint leaves any already
restored RAM object and vector copies under separate ownership, and does not
prove WAL/cache/backup erasure. There is still no packet capture, OS-service
attribution, whole-filesystem trace or cloud-volume verification. M11 remains
unverified. The original dated native evidence is retained; the current
[checkpoint verification](native-checkpoint-verification-2026-12-16.json) includes
new source/log hashes and actual toolchain identity. No native prompt, answer or
canary is copied into that report.

## Remaining M11 evidence

M6-08 remains unchecked. Before a complete privacy claim, agree the supported
host/configuration and exercise native document inputs and derived data across
storage, events/logging, model/service boundaries, cleanup and explicit export UI.
Use a synthetic per-run canary and approved local destinations; never import a
real document just to make a test representative. Test denies/cancels as well as
approved export, reopen, account changes and temporary-file cleanup.

[M6-07](../OfflineNetwork/README.md) still lacks complete responsible/delegated
OS-service attribution and adapter/platform coverage. Absence of a canary in
packet bytes does not prove no leakage: encryption, compression or transformation
can hide it. A sandboxed successful run, source inspection or a quiet app-process
capture is not universal egress proof. Record those limitations and resolve the
independent review's privacy scope before checking off M11. M6-06, M6-07 and
M6-08 remain distinct gates, not interchangeable test results.

Pre-PR verification on 2026-12-09: warning-free SDK build; 909 SDK functions
normally and with socket networking denied; six consumer checks normally and
with networking denied; 141 Python checks; strict formatting, layering, workflow
lint, source hashes, local links and whitespace checks pass. The six locality
functions also passed Thread Sanitizer during implementation. Core coverage is
99.80%, Runtime 98.46%, combined 98.79% (3,935/3,983 lines), above the 80% gate.
Compared with the preceding 98.85% combined result, this is 0.06 percentage points
lower; Runtime is 0.07 points lower and Core unchanged, with SDK sources unchanged.
These figures come from the root suite, not a combined coverage run including
this standalone package. Hosted CI has not yet been observed for this PR.
