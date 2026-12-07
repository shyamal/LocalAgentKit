# Public API review — M6-01

Reviewed 2026-12-07. This is an access-level and API-shape review of all seven library
products, not a 1.0 API/ABI freeze, security audit, or compatibility promise.
M6-02 defines versioning/deprecation policy; M6-03 owns the eventual freeze.

The [compiler inventory](2026-12-07-public-api.json) records every source-authored public
or open declaration visible in the installed macOS toolchain, including extension members,
protocol requirements/defaults, conformances, inheritance and availability annotations.
It excludes imported and location-free synthesized declarations. Compiler-generated
conformances in the inventory are observations, not additional stability guarantees.
The iOS demo build separately checks platform compilation; no cross-SDK ABI equivalence
is claimed. CoreAI's conditional initializer and platform availability were reviewed in
source. Future toolchains must regenerate and review their own inventory.

## Result

| Library | Retained authored declarations | Decision |
| --- | ---: | --- |
| Core | 567 | Portable protocol contracts, values, errors, configuration and retrieval helpers remain public. |
| Runtime | 236 | Host composition, custom planning, budgeting, memory, ingestion, execution and diagnostics remain public. Five implementation-only declarations removed. |
| Providers | 119 | Concrete platform adapters and their caller-supplied configuration remain public; bridge/storage implementations stay internal. |
| Tools | 109 | Tool conformances, scoped loaders/stores, registry and prompt formatter remain public. |
| SwiftUI | 54 | Observable host state, checklist and opt-in permission presentation remain public; mutation plumbing stays hidden. |
| Testing | 89 | Consumer-facing mocks, handlers and recorded inputs remain public so applications can test their own adapters. |
| AppIntents | 0 | Reserved placeholder, already described as such in README; no functional integration or stability claim. |

Total: **1,174** retained authored public declarations. The evaluation support and CLI
targets are not library products; their cross-target harness interfaces are excluded
from this consumer SDK review. Their public access does not imply a supported library.

## Changes and migration

| Former public surface | Decision | Consumer guidance |
| --- | --- | --- |
| PermissionManager and its init/authorize methods | Internal runtime policy plumbing; no exported signature needs this type. | Supply PermissionGate to AgentRuntime or ToolExecutor. The executor still enforces validation, permission, execution and observation in order. |
| EventBus.subscriberCount | Internal diagnostic used by subscriber-cleanup tests. | Own consumer task lifetimes; do not infer execution state from subscriber counts. EventBus itself remains public because standalone executors/budgeters accept it. |
| ExtractiveSummarizer.header | Internal wording of one summary implementation. | Consume structured history/budget reports; do not parse a fixed English prefix as a protocol. |

These are deliberate pre-freeze source-breaking visibility reductions. No deprecation
alias is introduced for an implementation detail. Existing internal tests retain access
with @testable. No permission rule or summary text changed.

The review also found out-of-range numeric conversions. ToolArguments.int now returns
nil for nonrepresentable doubles. Diagnostic signatures and prompt rendering preserve
large numeric text instead of trapping during an Int conversion. Ordinary integral
int/double equivalence is retained. Signatures remain diagnostic text, not canonical JSON,
a cryptographic digest, or a unique security identifier; loop detection compares structures.

## Retained API decisions

- Core protocols remain implementable by applications. Required methods, default local-only
  declarations, Sendable constraints, value initializers, typed failures and configuration
  preflight helpers are intentional public seams. Network requirements are provider assertions,
  not proof of zero traffic; M6-07/08 still own measured offline/privacy verification.
- Runtime's ArgumentRepairer, LoopDetector, EventBus, ContextBudgeter and input/report values
  support standalone host composition and diagnostics. untrimmedRequest is intentionally a
  diagnostic assembler; its documentation requires fit before generation. They are not hidden
  merely because AgentRuntime also uses them internally.
- AgentContext exposes goal/transcript/working-memory inputs for custom planners and read-only
  observations/skipped steps. Cursor, pending recovery, graph compilation, model replan state,
  call counters, broker, deadlines and prompt helpers remain internal. Custom planner state can
  live in workingMemory; public observation setters are not added.
- Workflow/graph declarations and planner decisions remain public. ModelDrivenPlanner remains
  experimental, opt-in and subject to the retained M5-03 no-go; reviewing its visibility does
  not promote it or promise native reliability. Exact stability labels belong in M6-02/03.
- Platform-specific types are confined to Providers/Tools/SwiftUI signatures. FoundationModels,
  NaturalLanguage and CoreAI configuration types are intentional concrete-adapter coupling,
  not dependencies of Core or Runtime. Private native stores, schema/error bridges and model
  storage helpers do not enter the authored inventory.
- AgentTool.execute remains public as a protocol witness. Calling it directly bypasses runtime
  validation/permission handling; use AgentRuntime or ToolExecutor to obtain those guarantees.
  Similarly, direct NoteStore persistence and AuditLogger.record are host-owned operations,
  not evidence that an agent action was authorized or an immutable audit journal.
- UI state setters stay private/file-private and pending approvals go through runtime IDs.
  PlanChecklist is a projection of events, not an authoritative per-step success ledger.
- Public mocks are a shipped testing product. Their script/control/recording methods are useful
  application test APIs and are retained rather than confused with private framework fakes.

Validation results are in [verification.md](verification.md).

## Reproduce and review future changes

```bash
swift package dump-symbol-graph --minimum-access-level public
# Use the directory printed by Swift:
python3 Scripts/public-api-inventory.py <graph-directory> --output /tmp/public-api.json
```

The generator requires all seven primary graphs, includes extension graphs, rejects
conflicting duplicate declarations, retains availability/conformance information, and
removes absolute checkout paths. Its tests cover filtering, ordering, identity checks,
placeholder handling and metadata retention. It is deliberately not a compatibility gate:
a future inventory diff requires a human decision, and a snapshot is not an API freeze.

The following file-by-file disposition accounts for every inventoried source file.
Member declarations and overloads are in the JSON inventory rather than duplicated here.

| Source file | Public declarations | Disposition |
| --- | ---: | --- |
| LocalAgentKitCore/Agent/AgentConfiguration.swift | 26 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/AgentError.swift | 37 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/AgentEvent.swift | 41 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/AgentInput.swift | 15 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/ExecutionLimits.swift | 9 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/LoopDetectionConfiguration.swift | 8 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/RuntimeInstrumentation.swift | 25 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Agent/ThermalPolicy.swift | 22 | Configuration, execution limits, events, errors and host diagnostics. |
| LocalAgentKitCore/Contacts/ContactSearching.swift | 11 | Portable contact adapter contract and summary values. |
| LocalAgentKitCore/Memory/ConversationStore.swift | 11 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Memory/EpisodicMemory.swift | 15 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Memory/MemoryRetrievalConfiguration.swift | 9 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Memory/MemoryStore.swift | 17 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Memory/SemanticMemory.swift | 14 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Memory/WorkingMemory.swift | 10 | Host storage contracts and typed task/conversation/semantic/episodic values. |
| LocalAgentKitCore/Model/LocalModelProvider.swift | 38 | Provider contract, request/response payloads and streaming defaults. |
| LocalAgentKitCore/RAG/Chunker.swift | 14 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/Document.swift | 11 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/DocumentLoader.swift | 6 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/IngestionProgress.swift | 14 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/Retrieval.swift | 17 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/RetrievalConfiguration.swift | 12 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/RAG/RetrievalPipeline.swift | 8 | Document/chunk/retrieval values and application ingestion/search configuration. |
| LocalAgentKitCore/Speech/SpeechRecognizer.swift | 7 | Portable input/output values and recognizer/synthesizer contracts. |
| LocalAgentKitCore/Speech/SpeechSynthesizer.swift | 10 | Portable input/output values and recognizer/synthesizer contracts. |
| LocalAgentKitCore/Tools/AgentTool.swift | 34 | Tool/schema/argument/value contracts needed by application tool authors. |
| LocalAgentKitCore/Tools/JSONValue.swift | 17 | Tool/schema/argument/value contracts needed by application tool authors. |
| LocalAgentKitCore/Tools/ToolArguments.swift | 9 | Tool/schema/argument/value contracts needed by application tool authors. |
| LocalAgentKitCore/Tools/ToolPermission.swift | 8 | Tool/schema/argument/value contracts needed by application tool authors. |
| LocalAgentKitCore/Tools/ToolSchema.swift | 28 | Tool/schema/argument/value contracts needed by application tool authors. |
| LocalAgentKitCore/Vision/VisionDocument.swift | 20 | Portable input and structured image/document observations. |
| LocalAgentKitCore/Vision/VisionProvider.swift | 44 | Portable input and structured image/document observations. |
| LocalAgentKitProviders/AppleSpeechRecognizer/AppleSpeechRecognizer.swift | 5 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/AppleSpeechSynthesizer/AppleSpeechSynthesizer.swift | 6 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/AppleVisionProvider/AppleVisionProvider.swift | 7 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/AppleVisionProvider/DocumentRecognition.swift | 8 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/AppleVisionProvider/ObjectDetection.swift | 8 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/AppleVisionProvider/TextRecognition.swift | 11 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/CoreAIEmbeddingProvider/CoreAIEmbeddingProvider.swift | 18 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/Diagnostics/OSLogRuntimeInstrumentation.swift | 3 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/Diagnostics/ProcessInfoThermalStateSource.swift | 3 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/FileVectorStore/FileVectorStore.swift | 6 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/FoundationModel/FoundationModelProvider.swift | 8 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/FoundationModel/LanguageModelProvider.swift | 8 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/FoundationModel/SchemaBridge.swift | 4 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/InMemoryVectorStore/InMemoryVectorStore.swift | 6 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/NLEmbeddingProvider/NLEmbeddingProvider.swift | 4 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/SwiftDataConversationStore/SwiftDataConversationStore.swift | 6 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitProviders/SwiftDataMemoryStore/SwiftDataMemoryStore.swift | 8 | Retain concrete adapter/configuration and protocol witnesses; native plumbing internal. |
| LocalAgentKitRuntime/AgentRuntime.swift | 12 | Host run lifecycle and human-input composition. |
| LocalAgentKitRuntime/ArgumentRepairer.swift | 4 | Standalone bounded repair for custom orchestration. |
| LocalAgentKitRuntime/ContextBudgeter.swift | 36 | Host fitting/configuration/diagnostic API, including preflight validation. |
| LocalAgentKitRuntime/ConversationMemory.swift | 7 | Host restore/checkpoint/history lifecycle. |
| LocalAgentKitRuntime/ConversationSummarizer.swift | 5 | Custom summarizer seam and default implementation; header internalized. |
| LocalAgentKitRuntime/EventBus.swift | 5 | Standalone executor/budget event composition; counter internalized. |
| LocalAgentKitRuntime/IngestionJob.swift | 10 | Host-owned background ingestion lifecycle. |
| LocalAgentKitRuntime/LoopDetector.swift | 8 | Standalone bounded repetition diagnostics. |
| LocalAgentKitRuntime/Planner/AgentContext.swift | 16 | Custom planner inputs and task facts; scheduler state remains internal. |
| LocalAgentKitRuntime/Planner/AgentPlanner.swift | 14 | Custom planner protocol, decisions and revisions. |
| LocalAgentKitRuntime/Planner/ModelDrivenPlanner.swift | 8 | Retained experimental opt-in planner. |
| LocalAgentKitRuntime/Planner/StateMachinePlanner.swift | 8 | Default ordered/open planner. |
| LocalAgentKitRuntime/Planner/TaskGraph.swift | 9 | Application graph declarations; compilation stays internal. |
| LocalAgentKitRuntime/Planner/TaskGraphPlanner.swift | 8 | Opt-in declared-graph scheduler. |
| LocalAgentKitRuntime/Planner/Workflow.swift | 48 | Application-declared actions, argument sources, guards and recovery. |
| LocalAgentKitRuntime/Security/AuditLogger.swift | 22 | Host audit retention, entry values and explicit export. |
| LocalAgentKitRuntime/ToolExecutor.swift | 16 | Standalone gated execution and host tool/gate contracts. |
| LocalAgentKitSwiftUI/AgentViewModel.swift | 32 | Retain observable/presentation contract; event and mutation plumbing nonpublic. |
| LocalAgentKitSwiftUI/PermissionConfirmationSheet.swift | 6 | Retain observable/presentation contract; event and mutation plumbing nonpublic. |
| LocalAgentKitSwiftUI/PlanChecklist.swift | 16 | Retain observable/presentation contract; event and mutation plumbing nonpublic. |
| LocalAgentKitTesting/MockContactStore.swift | 6 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockConversationStore.swift | 7 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockModelProvider.swift | 24 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockProviders.swift | 16 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockRuntimeInstrumentation.swift | 5 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockSpeechRecognizer.swift | 5 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockSpeechSynthesizer.swift | 5 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockThermalStateSource.swift | 5 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockTool.swift | 11 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTesting/MockVisionProvider.swift | 5 | Retain application-facing mock setup, witnesses and recorded input controls. |
| LocalAgentKitTools/CalculatorTool.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/Contacts/ContactsTool.swift | 10 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/CreateNoteTool.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/EventKit/CalendarTool.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/EventKit/ReminderTool.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/Files/FilesTool.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/Notes/NoteStore.swift | 12 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/Notes/SearchNotesTool.swift | 11 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/RAG/DocumentExtractor.swift | 3 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/RAG/DocumentSearchTool.swift | 10 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/RAG/PDFDocumentLoader.swift | 7 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/ToolPromptFormatter.swift | 2 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
| LocalAgentKitTools/ToolRegistry.swift | 9 | Retain application tool/store/loader/registry functionality; backend helpers internal. |
