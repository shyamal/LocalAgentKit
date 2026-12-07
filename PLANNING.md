# LocalAgentKit — PLANNING

**Status:** Pre-Phase 0 (no code yet — this repo currently contains only the PRD)
**Companion document:** [`LocalAgentKit-PRD-v0.2.md`](./LocalAgentKit-PRD-v0.2.md) — the PRD is the source of truth for *what* and *why*; this document is the source of truth for *how*.
**Last updated:** 2026-09-02

---

## 1. Vision

> **Make it as easy to build a private, autonomous, on-device AI agent as it is to build a traditional iOS feature.**

LocalAgentKit is the **agent orchestration layer Apple's on-device model APIs don't provide.**

Apple now handles model access. Since WWDC 2026, the Foundation Models framework accepts third-party and custom LLM providers (including MLX models) directly, and Core AI has replaced Core ML as the modern on-device runtime. Model abstraction is no longer a differentiator — it is table stakes that ships with the OS.

What every team still rebuilds by hand, on every project, is the layer *above* the model:

- the agent loop (goal → context → decide → act → observe → repeat)
- multi-step planning and replanning
- tool calling with schema validation and **permission enforcement**
- memory across turns and across sessions
- local RAG over the user's own documents
- loop and failure detection
- multimodal orchestration (vision, speech, documents)
- observable state and event streaming for UI

That is LocalAgentKit's product. The model provider protocol stays, but it exists for **testability and portability**, not as a claim of unique capability.

### What success looks like

```swift
import LocalAgentKit

let agent = LocalAgent(configuration: .default)
agent.register(CalendarTool())
agent.register(ReminderTool())
agent.register(DocumentSearchTool())

let result = try await agent.run("Prepare me for tomorrow's meetings.")
print(result.text)
```

…with no application code implementing the agent loop, tool routing, tool schemas, context budgeting, memory retrieval, permission workflows, or event streaming.

### Design commitments (non-negotiable)

| Principle | What it means in code |
|---|---|
| **Privacy first** | Local data → local processing → local storage → local inference. No silent network calls, ever. |
| **Offline first** | `networkPolicy: .never` is a *guarantee*, validated at configuration time — including rejecting a BYO-LLM provider that needs the network. |
| **Secure by default** | Anything above `readOnly` requires explicit user confirmation. This is the primary defense against prompt injection, not a checkbox. |
| **Model agnostic** | `AgentCore` never imports a concrete model framework. Swapping providers requires zero changes to core. |
| **Observable** | Every state transition is an `AgentEvent` on an `AsyncStream`, including context-budget utilization. |
| **Testable** | Every seam is a protocol. Every protocol has a mock. No component requires a device to unit-test. |
| **Validated, not assumed** | Planning/replanning ship only after measured reliability against the real on-device model. See Phase 0. |

### Anti-goals

Not a chatbot. Not a cloud platform. Not a model trainer. Not a centralized vector database. Not unrestricted device control. And explicitly **not** a re-implementation of the model abstraction Apple now ships natively.

---

## 2. Architecture

### 2.1 Layering

```text
┌──────────────────────────────────────────────────────────────┐
│  APPLICATION            SwiftUI · UIKit · App Intents        │
└───────────────────────────────┬──────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────┐
│  LOCALAGENTKIT                                               │
│                                                              │
│   ┌────────────────────────────────────────────────────┐     │
│   │  AGENT CORE  ← primary differentiator              │     │
│   │  Runtime · Planner · ContextBudgeter · Executor    │     │
│   │  LoopDetector · EventBus                           │     │
│   └───────────────────────┬────────────────────────────┘     │
│                           │  (protocols only — no concrete   │
│                           │   framework imports below here)  │
│      ┌──────────┬─────────┼─────────┬──────────┐             │
│      ▼          ▼         ▼         ▼          ▼             │
│   MODELS      TOOLS    MEMORY      RAG    MULTIMODAL         │
│      │          │         │         │          │             │
│      │      Registry   Working   Embedding  Vision           │
│      │      Permission Convers.  VectorSt.  Speech           │
│      │      Executor   Semantic  Chunker                     │
│      │      Audit      Episodic  Ingestion                   │
│      └──────────┴─────────┴─────────┴──────────┘             │
│                                                              │
│   ┌────────────────────────────────────────────────────┐     │
│   │  SECURITY  PermissionManager · AuditLogger ·       │     │
│   │            PrivacyPolicy · NetworkPolicyGuard      │     │
│   └────────────────────────────────────────────────────┘     │
└───────────────────────────────┬──────────────────────────────┘
                                ▼
┌──────────────────────────────────────────────────────────────┐
│  APPLE / LOCAL RUNTIMES                                      │
│  Foundation Models (incl. BYO-LLM, MLX) · Core AI ·          │
│  Vision · Speech · SwiftData · EventKit · Contacts · PDFKit  │
└──────────────────────────────────────────────────────────────┘
```

The rule that keeps this honest: **`AgentCore` compiles without importing `FoundationModels`, `CoreAI`, `Vision`, `Speech`, `SwiftData`, or `EventKit`.** If it can't, the abstraction has leaked. This is enforced as a build check, not a convention (§4.4).

### 2.2 Package structure (SwiftPM)

Multi-target from day one — a single blob target makes the layering rule unenforceable.

```text
LocalAgentKit/
├── Package.swift
├── Sources/
│   ├── LocalAgentKitCore/          # protocols + value types ONLY. Zero Apple-framework deps.
│   │   ├── Agent/                  #   LocalAgent, AgentConfiguration, AgentEvent, AgentError
│   │   ├── Model/                  #   LocalModelProvider, ModelRequest/Response, GuardrailRefusal
│   │   ├── Tools/                  #   AgentTool, ToolSchema, ToolPermission, ToolResult
│   │   ├── Memory/                 #   MemoryStore, Memory, MemoryQuery
│   │   ├── RAG/                    #   EmbeddingProvider, VectorStore, Chunker, Document
│   │   └── Multimodal/             #   VisionProvider, SpeechRecognizer, SpeechSynthesizer
│   │
│   ├── LocalAgentKitRuntime/       # the agent loop. Depends on Core only.
│   │   ├── AgentRuntime.swift      #   the actor that owns execution
│   │   ├── Planner/                #   StateMachinePlanner + ModelDrivenPlanner (Phase 0 decides default)
│   │   ├── ContextBudgeter.swift   #   first-class context-window accounting
│   │   ├── ToolExecutor.swift      #   validation → permission → execute → observe
│   │   ├── LoopDetector.swift
│   │   └── EventBus.swift
│   │
│   ├── LocalAgentKitProviders/     # concrete adapters — the only place Apple frameworks are imported
│   │   ├── FoundationModelProvider/
│   │   ├── SwiftDataMemoryStore/
│   │   ├── NLEmbeddingProvider/
│   │   ├── InMemoryVectorStore/
│   │   └── AppleVisionProvider/ , AppleSpeechProvider/
│   │
│   ├── LocalAgentKitTools/         # built-in tools (EventKit, Contacts, FileManager, …)
│   ├── LocalAgentKitSwiftUI/       # optional. AgentViewModel, event→state bridging.
│   ├── LocalAgentKitAppIntents/    # optional. AgentIntent bridging.
│   ├── LocalAgentKitTesting/       # MockModelProvider, ScriptedModel, fixtures. Ships to consumers.
│   └── LocalAgentKitEval/          # FR-029 reliability harness (executable + library)
│       └── Suites/phase0/          #   the Phase 0 scenario suites, bundled as resources (P0-18)
│
├── Tests/                          # mirrors Sources 1:1
├── Examples/
│   └── LocalAgentDemo/             # the SwiftUI reference app (Xcode project)
└── Benchmarks/                     # latency / memory / battery measurement
```

**Dependency direction is strictly one-way:** `Tools`/`Providers`/`SwiftUI` → `Runtime` → `Core`. Nothing depends on `Providers`. `Core` depends on nothing.

M4-01 adds a Core VisionProvider seam with encoded ImageInput, EXIF orientation
and VisionResult with category predictions. Providers’ AppleVisionProvider validates image
byte/pixel limits through ImageIO and classifies through Vision. The Testing target
supplies MockVisionProvider. Results and typed failures contain no native image
objects. Host invocation remains available independently of the runtime. M4-07 adds
AgentInput attachments; capture-to-tool orchestration remains M4-08. M4-02 adds an opt-in OCR initializer, native recognition
levels/language hints, Core text regions with normalized lower-left bounding boxes,
and joined text in observation order. Output limits fail rather than returning
partial text; native working memory and layout recovery need separate work.
M4-03 adds configured people/cat/dog detectors with Core located observations,
native detection confidence and category labels, normalized boxes, confidence
filtering and stable top-k selection. It uses revision-2 built-in requests and
the same image admission and cancellation path. M4-04 adds native document
recognition with Core transcripts, optional titles, paragraph groups and tables
with inclusive cell spans. Aggregate output limits fail before publication; the
first-image admission and cancellation path is shared. Semantic expense fields
and the receipt workflow remain M4-11.

M4-05 implements a Core SpeechRecognizer/AudioInput seam and Testing mock.
AppleSpeechRecognizer accepts recorded bytes, bounds encoded size and decoded
duration, and uses a private temporary file with SpeechAnalyzer. Feeding and final
result collection run concurrently; failure and cancellation request native
termination. Installed locale assets are required and provisioned by the host.
The native missing-asset path is verified; successful transcription remains
pending asset provisioning and a known recording. Capture remains host-owned; M4-07 adds runtime attachment integration. M4-06 adds the SpeechSynthesizer seam,
AudioOutput PCM WAV values and a mock. AppleSpeechSynthesizer uses available
Apple voice identifiers, a bounded callback queue, explicit input/output
limits, cancellation and a generation timeout. Native buffer objects remain in
Providers and only copied PCM values cross callback boundaries. The host owns
playback and storage.

M4-07 adds AgentInput (text plus image/audio/extracted-document attachments),
optional vision/speech recognition configuration and bounded preprocessing before
planning. Admission validates all source inputs before provider work. Extracted
excerpts carry untrusted-source labels, are interleaved across attachments and
share normal context budgeting with retrieval. Limits, run deadlines, thermal
checkpoints and cancellation apply before model calls; late provider results are
isolated from later runs. Count-only progress events report normalization, not
prompt inclusion. Conversation memory stores completed goals/answers, without
separate raw attachment or excerpt persistence. Quoted source text in answers
remains part of answer retention. The existing tool permission gate remains the
approval boundary.

M4-08 carries bounded normalized JSON values into AgentContext.inputValues,
separately from working memory and model excerpts. ArgumentSource.input selects
an attachment and path in code; missing or schema-incompatible input fails before
model argument generation. The existing executor still validates and authorizes
every invocation. A separate conservative structured-byte cap includes metadata
and escaped strings. Host camera/photo selection supplies authorized encoded
bytes; capture UI and expense interpretation remain receipt-demo work. Portable
integration tests cover broker approval/denial and durable note writes; a gated
native generated-image OCR check exercises the same path.

M4-09 adds active runtime Vision/Speech cancellation and recording-directory cleanup
acceptance, plus native synthesis cancellation synchronized on real PCM output.
A stale-approval regression exposed repeated planner call IDs across runs; runtime
invocations now receive unique execution IDs carried through events, permissions,
results and observations. Native STT success/cancellation remains pending installed
recognition assets and a known recording. Device cancellation/resource checks
remain separate from portable and native-Mac acceptance.

M4-10 adds a separate iPhone resource probe, portable paced runner and host JSONL
validator. Fixed synthetic OCR/speech fixtures and an idle phase retain raw
latency, sampled footprint, thermal, brightness and battery/charging observations.
Short, charging or incomplete phases cannot qualify for battery reporting. Wired
and unplugged physical OCR/synthesis evidence is recorded. The unplugged phases
observed no change at battery API resolution, which does not establish zero energy
or a battery budget. Native STT resource coverage remains pending assets. No SDK behavior or limits changed.

M4-11 implements receipt selection/camera capture in the demo host, bounded native
OCR, conservative field proposals and an editable review. An immutable reviewed
record enters AgentRuntime through a normalized document input binding and a
user-confirmation-tier expense tool. Amounts use integer minor units; only approved
fields persist in an actor-serialized, bounded atomic local store. Photos/raw OCR
are ephemeral and do not enter chat history. Scripted/native synthetic acceptance
passes. After sample-packaging and plain-photo OCR fixes, the user confirmed
scanner date/total extraction, approved saving and reopening on the iPhone.
Document scanning supplies cropped upright images; common date/total formats and
OCR columns are normalized without guessing ambiguous fields.

M4-12 adds an iPhone voice screen: explicit host speech-asset setup, bounded
microphone/file input, local transcription and editable review, a short response
workflow, native synthesis and in-memory playback. Revisions and audio ownership
prevent late playback after cancellation; raw voice/transcripts/replies are not
persisted by this screen. The user confirmed native microphone transcription,
correct spoken reply, Stop and a subsequent question on the phone. Native STT
cancellation timing and STT resource measurements remain M4-09/10 acceptance.


### 2.3 The agent loop

`AgentRuntime` is an `actor`. It owns all mutable execution state; nothing else mutates it.

```text
run(goal, attachments)
  │
  ├─▶ .started ────────────────────────────────────▶ event stream
  │
  ▼
ASSEMBLE CONTEXT ── ContextBudgeter allocates the window:
  │                  system+tools │ conversation │ RAG │ plan state
  │                  (configurable shares; trim/summarize before failing)
  ▼
PLAN (or re-plan) ─▶ .planCreated
  │
  ▼
┌── ITERATE (bounded: maxIterations, maxToolCalls, maxDuration, maxContext) ──┐
│                                                                            │
│  MODEL CALL ─▶ .thinking / .responseToken                                  │
│      │                                                                     │
│      ├─ .text            ──▶ done                                          │
│      ├─ .clarification   ──▶ surface to app, suspend                       │
│      ├─ .refused         ──▶ .guardrailRefused (TYPED — never a retry)     │
│      └─ .toolCall(s)                                                       │
│              │                                                             │
│              ▼                                                             │
│         VALIDATE ARGS against ToolSchema ── invalid ──▶ repair prompt (n×)  │
│              │                                                             │
│              ▼                                                             │
│         PERMISSION GATE (PermissionManager)                                │
│              ├─ none / readOnly ──────────────▶ proceed                    │
│              └─ userConfirmation / sensitive / destructive                 │
│                        └─▶ .permissionRequired ──▶ SUSPEND until resolved  │
│              │                                                             │
│              ▼                                                             │
│         EXECUTE ─▶ .toolStarted / .toolCompleted / AuditLogger              │
│              │     (parallel only where tools declare themselves safe)     │
│              ▼                                                             │
│         OBSERVE ─▶ .observationReceived                                    │
│              │                                                             │
│              ▼                                                             │
│         LOOP DETECTOR ── repeated (tool, args) signature? ──▶ terminate     │
│                                                or ask the user             │
│              │                                                             │
│              ▼                                                             │
│         PLAN STILL VALID? ── no ──▶ back to PLAN (replan)                  │
└────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
.completed(AgentResponse)   ·   or typed .error(AgentError)
```

Four design decisions worth stating explicitly:

1. **Suspension, not blocking.** Permission prompts and clarifications suspend the loop via a continuation. The runtime holds no thread and no lock while waiting on a human.
2. **Guardrail refusals are terminal, not retryable.** R3 says the on-device model refuses ordinary business tasks (health, finance, legal phrasing). Retrying a refusal burns battery and context to fail again. It surfaces as `GuardrailRefusal` so the app can fall back to a non-agentic path.
3. **Context budgeting happens before every model call, not on failure.** R2 says apps hit context-length errors in production. `contextLimitExceeded` is the outcome after trimming and summarization have both failed — not the first line of defense.
4. **The permission gate sits between argument validation and execution.** A schema-valid tool call from an injected instruction is still stopped there. That ordering *is* the prompt-injection mitigation.

M1-PR-05 streaming: final answers use `ModelRequest.Purpose.answer`; other requests
remain internal decisions. Only tool-free answer requests emit append-only
`responseToken` fragments. A default provider overload preserves non-streaming
implementations; FoundationModelProvider converts cumulative snapshots from a
fresh session into suffixes. The event bus closes each response channel before
terminal delivery so callbacks from abandoned operations cannot enter later turns.
Partial UI text is discarded on failure/refusal/clarification; completion is final.

### 2.4 Planner: two implementations behind one protocol

The single biggest open risk (R1) is whether a compact on-device model can drive multi-step planning. The architecture refuses to bet on the answer:

```swift
protocol AgentPlanner: Sendable {
    func plan(goal: Goal, context: AgentContext, tools: [ToolDescriptor]) async throws -> AgentPlan
    func revise(plan: AgentPlan, observation: ToolObservation) async throws -> PlanRevision
}
```

- **`StateMachinePlanner`** — deterministic control flow; the model is consulted for *individual* decisions ("which tool for this step?", "is this step satisfied?"). Robust, dull, and always shippable.
- **`ModelDrivenPlanner`** — the model emits and revises a whole plan. More capable, unproven on-device.

**Phase 0 chose: `StateMachinePlanner` is `.default` in v0.1** (2026-09-23, P0-15 — see [`docs/decisions/0002-planner-default.md`](./docs/decisions/0002-planner-default.md)). Multi-step completion measured **14–28% against the >95% M5 bar**, and the dominant model-side failure is grounding: the right tool is called, but values from earlier tool results don't carry into the next call. Both planners still ship; the config picks. This was the one-line change the design left room for, instead of an architecture rewrite. `ModelDrivenPlanner` is promoted only if M5-03 re-measures above the bar. P0-17 then scoped the requirements themselves (decision 0003): FR-026's capabilities — sequencing, conditionals, dependencies, retries, completion detection — ship in v0.1 implemented deterministically, and FR-027 ships as deterministic recovery; the model-driven halves are Milestone 5.

M1-RT-12 implementation (2026-11-02): `.modelDriven` selects an experimental
bounded linear-sequence planner. It asks for tool names, step instructions and a
final-answer instruction, validates the proposal, then compiles it to the existing
workflow execution path. Argument generation still uses observed facts, schema
repair and the runtime-budgeted model. No model-generated conditions, explicit
binding expressions, alternatives or open-ended replanning are implemented; those
remain M5-01/M5-02. Permission enforcement and terminal refusal behavior are shared
with the default planner. No real-model reliability result is claimed for this
configuration; M5-03 is still required before changing the default.

M5-01 update (2026-11-20): the experimental proposal now includes exact earlier-step
argument bindings, validated JSON literals, flat result guards (all/any), bounded
retries and empty-result skip. The whole ordered conditional workflow validates
before execution and reuses the deterministic interpreter. Bound values are type
checked before argument repair so incompatible observed facts cannot be replaced
by model guesses. Open-ended replanning remains M5-02; parallel/DAG scheduling
remains M5-04/05. This supersedes the earlier linear-only limitation. No default
promotion or real-model reliability claim is made; M5-03 remains open.

M5-02 update (2026-11-20): `.modelDriven` now supports bounded suffix revisions
following exhausted tool failures or unexpected empty results. One revision is
enabled by default (configurable zero through three). Completed steps and typed
facts survive; protected tools already attempted are excluded from new proposals.
New tools retain permission checks. Revisions publish `.planCreated` through
`PlannerDecision.revisePlan`, consume an iteration and never reset run limits.
Denial, refusal, cancellation, invalid bindings and limits remain terminal. This
supersedes the earlier no-replanning limitation; no real-model quality or default
promotion is claimed, and M5-03 remains open.

M5-03 remeasurement (2026-11-21) completed on Mac27.2.1/M5 Max and iOS27.2/iPhone15Pro.
Model-driven completed 0/30 goals on both; state-machine open completed 4/30 and
2/30. Neither grounded fixture result supports promotion. Keep the state-machine
default without claiming open-mode reliability above the target. This closes the
remeasurement/decision task with a no-go, not a real-tool M5 pass. Paired raw reports,
independent replay, provenance and thermal limitations are retained in
`docs/planner-measurement-verification.md`; decision 0002 is reaffirmed.

M5-04 (2026-11-22): custom planners can emit independent concrete calls through
`PlannerDecision.callTools`. Runtime reserves the whole batch against limits and
loop detection; executor snapshots/validates all tools and obtains confirmations
serially before work. At most four calls overlap only when every tool declares
parallel safety; otherwise the batch serializes. Observations retain input order,
per-call events retain execution IDs/order, and failures cancel siblings without
resetting budgets. Existing planners remain ordered; opt-in TaskGraphPlanner validates declared DAGs and
schedules ready layers (M5-05), keeping recovery-bearing nodes serial. AgentViewModel exposes all active calls. No native speed/energy claim is made.

M5-06 extends loop admission with opt-in tool-specific text equivalence rules in
AgentConfiguration.loopDetection. Case/spacing normalization and declared phrase groups
are deterministic; unconfigured values stay exact. Structural JSON comparison prevents
rendered-signature collisions and safely normalizes equivalent numeric values. No model
or embedding work is added. Unknown paraphrases still rely on ordinary run limits; see
the SemanticLoopDetection DocC guide.

M5-07 exposes an event-derived PlanChecklist on AgentViewModel and renders it in the
demo. Optional ToolCall.planStepID correlates activity without parsing IDs or guessing
from tool names. Revisions retain only unchanged-step evidence. A returned result is
not step-success evidence; unobserved and stopped rows stay distinct. No scheduler,
persistence or new engine state is introduced.

### 2.5 Concurrency model

Swift 6 strict concurrency, full checking, no exceptions:

- `AgentRuntime` — `actor`. Sole owner of execution state.
- `ToolRegistry` — `actor`. Registration and lookup are serialized.
- `AgentTool`, `LocalModelProvider`, `MemoryStore`, `VectorStore` — `Sendable` protocols with `async throws` requirements.
- Events — `AsyncStream<AgentEvent>`, multicast so UI and logging can both subscribe.
- Cancellation — cooperative `Task` cancellation propagating to model inference, RAG, tool execution, vision, and speech. Every `await` in the loop is a cancellation point; tools that can't be cancelled must say so in their descriptor.
- Nothing in the SDK touches `@MainActor` except `LocalAgentKitSwiftUI`.

### 2.6 Data flow: RAG

```text
Document (PDF/TXT/MD) ─▶ Extractor ─▶ Chunker ─▶ EmbeddingProvider ─▶ VectorStore
                                                                          │
Query ─▶ EmbeddingProvider ─▶ similarity search ─▶ top-k ─▶ ContextBudgeter ─▶ prompt
```

M3-01 supplies synchronous PDF text-layer extraction through Tools’ `PDFDocumentLoader`, returning only a Core `Document`; Core’s text/Markdown loader remains framework-free. Local regular files are byte-bounded before PDFKit, with page/character limits, copy-permission/password checks and typed cancellation between reads/pages. Empty/image-only inputs fail; mixed PDFs return only existing text layers, without OCR/layout/page citations. M3-02 adds Tools’ `DocumentExtractor` dispatch for PDF/TXT/Markdown files and already-decoded text, with shared bounded regular-file reads and pre-cleanup character limits. Core provides pure text/Markdown normalization without importing PDFKit; its original file API remains source compatible. M3-03 makes structure-aware chunking the default: paragraphs are packed within literal ATX heading sections, preserving fitting fences/list blocks; oversized blocks fall back to overlapping word windows. Structural boundaries are not overlapped. Explicit `.wordAligned` retains preceding behavior. Tools can preserve Markdown source through `preserveMarkdownStructure: true`; the default extraction cleanup remains compatible. No Markdown AST, layout recovery or retrieval-quality claim is implied.

M3-05 adds Providers’ `FileVectorStore`. M3-12 writes version-2 binary property-list snapshots with little-endian Float32 vector bytes and retains reads of version-1 JSON snapshots. Reads leave legacy storage intact; the first successful mutation atomically migrates it. The actor owns the file with bounded reads/encoded writes, explicit embedding-space/dimension validation, whole-batch upserts, removal, atomic replacement before cache publication and deterministic exact cosine search. Share one instance per file; independent writers and external edits are not coordinated. Full-cache/search/snapshot copies target small corpora, without ANN/resource or power-loss guarantees. No new Core protocol or runtime dependency is introduced.

M3-06 adds Runtime’s explicitly owned `IngestionJob`: a detached utility-priority task sequentially evaluates lazy `DocumentIngestionSource` values, chunks documents, embeds and inserts bounded batches through existing protocols. Separate bounded/coalescing AgentEvent ingestionProgress snapshots expose running/completed/cancelled/failed states and acknowledged commits. Cancellation checks surround awaits; committed batches survive cancellation/failure with no rollback/retry. Sources and embedding providers declare network requirements for preflight; hosts own store policy, authorized file scope and job lifetime. This is not OS background entitlement, a durable scheduler, a whole-document memory bound or forced interruption of native work. The existing direct ingest API remains unchanged. Resource/battery measurements remain M3-08/M6-05.

M3-07 now supplies opt-in Core `RetrievalConfiguration`: a bounded candidate window, finite/nonblank score selection, stable descending ranking, inclusive optional thresholds and ID/exact-text/whitespace-normalized deduplication before top-k. Pipeline scored/text APIs, optional automatic-RAG settings and a validated DocumentSearchTool initializer share this path; preceding limit-only defaults remain unchanged. There is no refill or semantic deduplication. No threshold is calibrated: independent application/no-answer annotations and frozen held-out evaluation remain outstanding, so M3-07 stays in progress. See the RetrievalSelection DocC guide for calibration requirements.

M3-08’s standalone release benchmark pins 0/1,000/5,183/10,000 generated 1,024-character passages, 384/512 dimensions, two exact stores and three fresh-process repeats. Warm store-only query p95 remains below 13 ms on the measured M5 Max host, so no ANN is added. File snapshot allocation is the observed bottleneck: 5,183 × 512 produces 36.6 MiB JSON (over the unchanged 32 MiB default) and 266.7 MiB process RSS high water; M3-12 tracks compact/paged storage/decode investigation. These are synthetic capacity axes, not relevance, live index heap or iPhone/battery certification. Raw samples/provenance and preselected assessment targets are in Benchmarks/RetrievalScale.

M3-09 adds a test-only twelve-case adversarial corpus, exercising TXT/Markdown extraction and both automatic RAG and actual DocumentSearchTool output. Scripted worst-case calls reach every guarded tier; denial prevents execution/events/audit, default-broker controls require explicit decisions, and cancellation cannot be revived by stale approval. This tests authorization boundaries, not real-model resistance or answer/output safety. The original M1-SE-04 regressions remain; see docs/adversarial-rag-corpus.md.

M3-10’s demo prototype adds an isolated, ephemeral user-PDF session via the native picker and scoped extraction. Ingestion is bounded/cancellable with progress; a fixed read-only search/answer workflow uses one model call and the existing context budget, and same-name replacement resets chat identity. It uses the current NaturalLanguage path, not M3-11 MiniLM/Core AI, with no calibrated answerability claim. Real user-PDF device acceptance remains open; see docs/pdf-demo-verification.md.

### 2.7 Security architecture

| Control | Rank | Role |
|---|---|---|
| Permission tiers + mandatory confirmation above `readOnly` | **1** | The actual defense. Nothing above `readOnly` executes without a human. |
| Schema-validated structured tool calls | 2 | Stops malformed/ambiguous calls. Does **not** stop a valid-but-wrong call. |
| Max iterations + loop detection | 3 | Bounds damage from a confused or manipulated agent. |
| Audit logging | 4 | After-the-fact visibility. Not prevention. |
| Sandboxing, context isolation, I/O validation | 5 | Defense in depth. |

`NetworkPolicyGuard` validates the whole configuration at construction: with `.never`, a BYO-LLM provider that requires network is a **startup error**, not a runtime surprise.

---

## 3. Technology stack

### 3.1 Language & build

| | Choice | Why |
|---|---|---|
| Language | **Swift 6.x**, strict concurrency, complete checking | The PRD demands actors/`Sendable`/`AsyncSequence`; strict mode makes the concurrency model verifiable rather than aspirational. |
| Package manager | **Swift Package Manager**, multi-target | Zero-friction consumption (`.package(url:)`); targets enforce the layering rule. |
| Min deployment | iOS 26+ / macOS 26+ (iPadOS shares the iOS floor; visionOS 26.0 already carries the same `FoundationModels` availability per the real release `.swiftinterface` — not "to follow" as this table previously said) | `FoundationModels`'s real availability annotations, confirmed against the release SDK — see `docs/phase-0-findings.md`. |
| Xcode | Latest release + latest beta side by side | The beta toolchain is required to run the FR-029 harness against OS betas (R4). Installed 2026-09-10 (Xcode 27.0, 27A5252f) and used to resolve open question 1 / task P0-03; M0-16 confirms both toolchains build the package. |

*SDK availability and framework module names have now been checked against **both** the release and the Xcode 27.0 beta SDK — see open question 1 (resolved) and `docs/phase-0-findings.md` §1–2. `CoreAI.framework` exists in the beta SDK but is a tensor runtime, and Foundation Models does expose a third-party model protocol. **The platform floor in `Package.swift` is final at macOS/iOS 26.4** per decision 0004.*

### 3.2 Apple frameworks

| Framework | Used for | Isolated in |
|---|---|---|
| **Foundation Models** | System inference on 26.4+; app-owned LanguageModel adaptation on 27+ | `FoundationModelProvider`, `LanguageModelProvider` (decision 0006) |
| **Core AI** | Opt-in MiniLM-compatible embeddings from a host-supplied model and tokenizer on OS 27 (M3-11, decision 0009). Text generation uses the separate model-provider seam (decision 0004). | `LocalAgentKitProviders` |
| **Foundation / binary property lists, legacy JSON and file I/O** | Versioned local vector snapshots and exact cached cosine search | `FileVectorStore` in Providers |
| **Foundation / ProcessInfo** | Opt-in thermal snapshot adapter; policy and events remain in Core/Runtime | `ProcessInfoThermalStateSource` in Providers |
| **OSLog** | Opt-in content-free runtime logging and signpost intervals | `OSLogRuntimeInstrumentation` in `LocalAgentKitProviders` |
| **Natural Language** (`NLEmbedding`) | Default on-device embeddings for RAG v0.3 | `NLEmbeddingProvider` |
| **SwiftData** | Memory persistence (working/conversation/semantic/episodic) | `SwiftDataMemoryStore` |
| **Core Data** | Read-only store version/family preflight before SwiftData opening | `StoreCompatibility` (Providers only) |
| **Vision / ImageIO** | M4-01 image classification and bounded orientation-aware image preflight; M4-02 opt-in OCR; M4-03 located people/cat/dog detection; M4-04 native document text and table structure | `AppleVisionProvider` in Providers |
| **Speech** / **AVFAudio** | Recorded-file STT with installed SpeechTranscriber assets; M4-06 local PCM WAV synthesis | `AppleSpeechRecognizer` / `AppleSpeechSynthesizer` in Providers |
| **EventKit** | Calendar + Reminders tools | `LocalAgentKitTools` |
| **Contacts** | Contacts tool | `LocalAgentKitTools` |
| **PDFKit** | PDF text extraction for RAG | `LocalAgentKitTools` / RAG ingestion |
| **App Intents** | Siri / Apple Intelligence surface | `LocalAgentKitAppIntents` |
| **SwiftUI** | Optional integration + demo app | `LocalAgentKitSwiftUI`, `Examples/` |
| **OSLog / Signposts** | Structured logging, instrumentation | Runtime |

### 3.3 Third-party dependencies

**Target: zero runtime dependencies in the shipping SDK.** A privacy-first SDK that drags in a transitive dependency tree is a contradiction, and every dependency is a supply-chain question an enterprise reviewer will ask.

Permitted exceptions, dev/test-only, not linked into consumer apps:

| Package | Scope | Purpose |
|---|---|---|
| `swift-testing` (bundled) | test | Primary test framework; XCTest only where needed |
| `swift-docc-plugin` | build | API documentation generation |
| `swift-format` | dev | Formatting, CI-enforced |
| `swift-argument-parser` | eval target only | CLI for the FR-029 harness |
| `package-benchmark` *(evaluate)* | benchmarks only | Regression-tracked performance measurement |

Any proposal to add a runtime dependency needs an explicit written justification in the PR.

### 3.4 Storage

- **Memory:** SwiftData first (`SwiftDataMemoryStore`), `MemoryStore` protocol keeps SQLite/GRDB viable later. M2-01 defines internal `MemorySchemaV1` in Providers, preserving Core `Memory` identity/content/creation date and encoding app-defined metadata as JSON `Data`. Versioned schema 1.0.0 establishes the initial storage shape; M2-02 adds a public `SwiftDataMemoryStore` value wrapper sharing a private `@ModelActor` context, explicit file/in-memory placement and CloudKit disabled. Saves upsert by ID; searches use localized content substring matching and deterministic newest-first ordering; absent-ID deletes do nothing. Matching rows are materialized before limiting, so this is a small-store implementation. M2-05 adds Core `SemanticMemory` facts/preferences encoded with versioned, namespaced metadata in the existing schema. `MemoryQuery.metadata` exact constraints apply before limits in both SwiftData and the mock; typed save/search helpers use the existing protocol. App-owned IDs control replacement/deletion, with no automatic extraction or runtime injection. M2-06 adds Core `EpisodicMemory` events/actions through the same protocol with separate occurrence/recording dates; versioned metadata preserves occurrence precision, while search ordering follows each store (SwiftData uses recording date). Recording is explicit and never authorizes execution/replay. M2-07 reads the configured MemoryStore once per run with a goal/recent query, exact constraints and bounded count. Typed records become labelled reference passages after RAG in the shared retrieval allocation, fitted before every model call. Search failures emit a best-effort event; cancellation/run deadlines remain terminal. MemoryStore now declares network requirements for construction-time offline validation. No automatic memory writes are added. M2-08 establishes independent immutable schema histories with explicit plans and a read-only Core Data metadata preflight to reject unsupported versions/wrong families before writable opening; plans alone did not prohibit a test downgrade. Production remains V1, while test-only V2 fixtures verify upgrades and retention. Host-owned exclusive access, backup/recovery and per-upgrade preservation tests are required; see docs/decisions/0007-memory-store-migrations.md. SwiftData model objects stay within the provider; only Core values cross the seam.
- **Conversation checkpoints:** M2-04 adds an explicit `ConversationStore` seam for atomic whole-transcript load/save/delete by stable conversation UUID. This is distinct from `MemoryStore` text search, which has no exact session lookup or atomic transcript replacement operation. Its SwiftData provider uses a dedicated schema and file with CloudKit disabled; generic memory records are not mixed with checkpoint payloads. `ConversationMemory.restore` validates and optionally prunes history; the host checkpoints after awaiting `AgentRuntime.run`. No automatic runtime I/O is added. Defaults reject network-requiring checkpoint providers. Durable text/semantic/episodic retrieval is available separately under M2-07; transcript restore/checkpoint remains explicit, and M2-14 wires the demo to a stable identity and dedicated conversation.store, restoring display turns and saving after runtime.run returns. Failed saves retain the visible answer and do not replay actions.
- **Memory verification (M2-13):** deterministic checkpoint/restore/summarization concurrency regressions and a reopened-store integration test cover conversation, semantic, episodic and task facts reaching one budgeted prompt without persisting task data. Retention-cap multiplication saturates on overflow. Per-file line evidence and scope/limitations live in docs/memory-test-coverage.md; provider failure paths are not claimed exhaustive, and app resume is covered separately by M2-14.
- **Working memory:** M2-03 uses Core `WorkingMemory` as the backing value for task bindings, including nested JSON paths and empty-result flags. Runtime publishes `workingMemoryUpdated` snapshots after planner callbacks and resets task facts at each run. Successful open-mode calls are stored by call ID. Snapshots remain inspectable after a run but never write to `MemoryStore`; conversation persistence is M2-04.
- **Vectors:** start with an in-memory + file-backed flat store. Brute-force cosine similarity is genuinely fine for the tens-of-thousands-of-chunks scale a single user's document set produces on a phone. Introduce an ANN index only when a benchmark — not intuition — says it's needed.
- **Audit log (decision 0008, M2-12):** bounded session-only recording-order window, default 1,000 entries and 4,096 characters per argument signature. Explicit clear/eviction counts; no automatic persistence, sync or calendar TTL. Version-one JSON snapshots use epoch-millisecond dates and string permission labels, omit arguments by default and return bytes without I/O. Host owns durable retention/export destinations; this is not a tamper-evident or exhaustive attempt ledger.

### 3.5 Testing & quality

| Layer | Tooling |
|---|---|
| Unit | `swift-testing`, `MockModelProvider`, `ScriptedModelProvider` — no device required |
| Integration | Real providers on simulator/device |
| Agent evaluation | Scenario suite: goal → expected tools → expected result → max iterations → permission expectations |
| Reliability regression (FR-029) | `LocalAgentKitEval` — runs per release **and per OS beta** |
| Performance | `Benchmarks/` — latency, peak memory, model load/unload |
| Coverage | 80%+ on core components (M4), CI-gated |

---

## 4. Required tools

### 4.1 Development environment (must be installed)

| Tool | Version / notes | Purpose |
|---|---|---|
| **macOS** | Current major release | Required for the SDKs |
| **Xcode** | Latest release | Primary IDE, simulators, Instruments |
| **Xcode beta** | Latest beta, side-by-side | R4 — running the reliability harness against OS betas |
| **Swift toolchain** | 6.x (bundled with Xcode) | Build, test, SwiftPM |
| **Apple silicon Mac** | M-series | On-device model inference is not usable on Intel |
| **Physical iPhone/iPad** | Apple Intelligence-capable | Foundation Models behavior, thermals, and battery cannot be measured in the simulator |
| **Apple Developer account** | Paid | Device provisioning, EventKit/Contacts entitlements, TestFlight |
| **git** | — | Version control (**note: this directory is not a git repo yet — `git init` is task #1**) |
| **swift-format** | Latest | Formatting, CI-enforced |
| **Instruments** | Bundled | Time Profiler, Allocations, Energy Log, Signposts |
| **`gh` CLI** | Optional | PR/issue workflow |

### 4.2 CI

| Need | Choice |
|---|---|
| Runner | macOS runner with current Xcode (GitHub Actions `macos-latest`, or self-hosted Apple silicon) |
| Per-PR | build all targets · `swift test` · swift-format lint · coverage gate · **layering check** |
| Per-release | full eval scenario suite + FR-029 harness on device |
| Per-OS-beta | FR-029 harness → drift report (R4) |
| Docs | DocC build + publish |

The Mac release/beta evaluation workflow is implemented locally in
`.github/workflows/evaluation.yml` (M1-EV-07); see
[runner setup and evidence rules](docs/evaluation-ci.md). Activation and live
stable/beta verification remain pending because no model runners are registered.
The workflow covers installed Mac OS versions, not physical-iPhone measurements.
M1-EV-08 embeds a scoped M5 fixture assessment in multi-step reports and CI artifacts;
required-action coverage and real-tool verification remain explicit. See
[continuous M5 evidence](docs/evaluation-harness.md#continuous-m5-evidence-m1-ev-08).

**Layering check** (cheap, high-value): fail the build if `LocalAgentKitCore` or `LocalAgentKitRuntime` contains an `import` of `FoundationModels`, `CoreAI`, `SwiftData`, `PDFKit`, `Vision`, `Speech`, `EventKit`, `Contacts`, or `SwiftUI`. Grep-level is sufficient. This is the one test that keeps M3 ("replace the model provider without touching AgentCore") true a year from now.

### 4.3 Agent tool catalog (the tools the SDK ships *to* agents)

Distinct from developer tooling — these are `AgentTool` conformances.

| Tool | Permission | Framework | Ships in |
|---|---|---|---|
| `CalculatorTool` | `.none` | — | **MVP** |
| `CalendarTool` (read) | `.readOnly` | EventKit | **MVP** |
| `ReminderTool` (create) | `.userConfirmation` | EventKit | **MVP** |
| `DocumentSearchTool` | `.readOnly` | RAG | **MVP** |
| `NotesTool.tools` → `CreateNoteTool` / `SearchNotesTool` | `.userConfirmation` / `.readOnly` | App-local JSON `NoteStore` | v0.2 |
| `ContactsTool` (`search_contacts`) | `.sensitive` | Contacts; Core `ContactSearching` / Testing mock | v0.2 |
| `FilesTool` (`search_files`) | `.readOnly` | FileManager; explicit host roots, metadata only | v0.2 |
| *File delete, message send, etc.* | `.destructive` | — | Post-MVP; used to exercise the destructive tier |

M2-09 retains the demo's existing notes.json encoding/location rather than replacing it with a second SwiftData backend. The shared NoteStore actor offers title/body search and fail-closed reads, with cache publication only after atomic writes. Search returns bounded previews; both tools are exported via NotesTool.tools. The demo registers the pair while its canonical related-notes turn still searches bundled RAG fixtures. The supplemental notes-local probe leaves the Phase 0 baseline unchanged.

M2-10 adds sensitive ContactsTool search behind Core ContactSearching/ContactSummary and MockContactStore. The lazy actor-owned Contacts backend reads only after agent approval, enforces independent OS authorization, supports iOS limited access and returns bounded name/company/job-title/email/phone cards. It scans accessible unified contacts locally for name/company/role substring matches; no framework objects cross into Core/Runtime. Host purpose strings/macOS capabilities and a real app-bundle consent check are documented; no device-data read or physical consent validation was performed during implementation.

M2-11 adds FilesTool metadata search with mandatory host-supplied local directories and no model-controlled paths. It skips links/aliases, hidden/package/cloud items, rechecks anchored roots, caps traversal/results and reports incomplete scans explicitly. Results contain root-relative locations and metadata, never document contents. Filesystem ownership/OS sandboxing remain the security boundary; check/open races are not a filesystem jail. The host owns picker/bookmark grants, and no new roots are registered automatically in the demo.

Every tool must declare: `name`, `description`, `schema`, `permission`, whether it is **parallel-safe**, and whether it is **cancellable**. The last two are additions to the PRD's `AgentTool` protocol that the runtime needs in order to schedule and cancel correctly.

M1-DC-03's `Examples/CustomTool` demonstrates an application-owned
`TemperatureTool` (`convert_temperature`, `.none`, no framework dependency).
It is a teaching example, not a new SDK-shipped built-in. Its implementation and
runtime entry point total 70 application source lines; independent developer
validation of M2 remains pending.

### 4.4 Repository scaffolding still to create

Nothing but the PRD exists yet. The bootstrap list:

- [ ] `git init` + `.gitignore` (Swift/Xcode)
- [ ] `Package.swift` with the multi-target layout from §2.2
- [ ] `CLAUDE.md` — conventions, layering rule, build/test commands
- [ ] `README.md` — positioning, quick start, install
- [ ] `.github/workflows/ci.yml` — build, test, lint, coverage, layering check
- [ ] `.swift-format`
- [ ] `CONTRIBUTING.md` + `SECURITY.md` (M13 depends on extension being genuinely easy)
- [ ] DocC catalog
- [ ] `Examples/LocalAgentDemo` Xcode project

---

## 5. Execution plan

### Phase 0 — Feasibility spike **(gates everything)**

Nothing in §2.2 gets built until this reports. It is a throwaway spike, not the beginning of the SDK.

Measure, against the real shipping on-device model:

1. **Structured tool-call validity rate** — a fixed set of representative goals with known-correct tool calls.
2. **Multi-step completion rate** — 3–5 step tasks, end to end.
3. **Guardrail refusal rate** on *ordinary* business tasks (expenses, scheduling, notes) — the R3 signal.
4. **Context budget behavior** under realistic conversation + RAG + plan load — the R2 signal.

**Go/no-go:** does `ModelDrivenPlanner` or `StateMachinePlanner` become the v0.1 default (§2.4)? Below the >95% M5 target, it is the state machine — and that is a *successful, shippable* outcome, not a failure.

The throwaway spike code becomes the seed of `LocalAgentKitEval` (FR-029).

M5-08 adds a separate versioned `multi-step-extended` fixture suite for longer chains,
fan-in, conditional outcomes, empty recovery, untrusted text and multiple writes. Both
planner choices use the existing runner/scorer; supplemental schema-1 reports do not
enter the frozen schema-3 M5 assessment population. CI validates both suites against the shared catalog.
Scripted tests prove harness contracts; native model quality remains unmeasured here.

M5-09 adds `LocalAgentKitEval verify-loops`: fixed synthetic planners exercise runtime
loop admission, batching, approvals and history reset without native generation. Retained
protocol-1 evidence separates 33 loop detections, 12 controls and six limit boundaries.
Default periods above three and unknown paraphrases are not claimed detected. CI runs
the protocol; docs/loop-detection-verification.md records M8 scope and limitations.

### Milestones

| | Scope | Key exit criterion |
|---|---|---|
| **Phase 0** | Feasibility spike | Planner decision made and written down |
| **v0.1** | Runtime · Foundation Models provider · tools · registry · permissions · events · conversation memory · basic RAG · FR-029 harness · SwiftUI demo | Demo runs the four-turn scenario end to end; M5/M6/M7 measured |
| **v0.2** | SwiftData memory: conversation + semantic | Context survives app restart |
| **v0.3** | RAG: PDF ingestion, chunking, embeddings, vector search | Demo answers from a real user PDF |
| **v0.4** | Multimodal: Vision, OCR, Speech | Receipt → structured expense works |
| **v0.5** | Advanced agents: planning, replanning, parallel tools, dependencies, loop detection | M8 (loop detection) verified |
| **v1.0** | Stable API, docs, examples, perf, security audit, full test suite | Harness results published in release notes |

### Definition of done (every PR)

Builds warning-free under strict concurrency · unit-tested with mocks · no new `Core`/`Runtime` framework imports · public API documented · typed errors, no `fatalError` in library code · no new runtime dependency without written justification · events emitted for any new observable state.

---

### Public API review (M6-01)

The 2026-12-07 access-level review retains 1,174 source-authored public library
declarations across seven products. Permission policy plumbing, subscriber diagnostics
and summary-prefix wording are internal. Public numeric conversion/signature helpers
and bound-value rendering no longer trap on out-of-range doubles.

The compiler/SDK-specific inventory and file-level retention/migration decisions live in
`docs/api-review/`. They are review evidence, not the frozen compatibility contract.
M6-02 defines shared SemVer releases, pre-1.0 breaking-minor boundaries and a stable
notice window of one subsequent minor and 90 days before normal major removal (decision 0010).

M6-03 freezes the 1.0 source candidate under contract `1.0-candidate-2026-12-07`, with
separate macOS/iOS compiler baselines and actual public accessor evidence. CI flags all
captured interface changes for review and never records baselines. The guarantee and
review procedure are in `API/README.md` and the APIStability DocC guide. This is a source
contract, not an ABI promise, a published release or completion of production quality gates.
The AppIntents product remains an empty reserved placeholder.

### Host performance pass (M6-04)

The 2026-12-07 pinned retrieval rerun meets its exploratory host targets with unchanged
store sources; OS/tool context differs from M3-12, so lower observed metrics are not an
SDK optimization claim. A new native caller lifecycle protocol records construction,
prewarm dispatch, response-only/setup-inclusive latency and process peaks. It cannot
observe cold system-model load completion, service-wide memory or force unloading.

No new cache/ANN/default policy is justified by these host observations. The initial new
harness timing-unit failure is retained and excluded; corrected measurements and unit/replay
guards are in `Benchmarks/ModelLifecycle` and `Benchmarks/PerformancePass`. Physical full-agent
battery/thermal profiling remains M6-05. See `docs/production-performance-verification.md`.

## 6. Open questions

Carried from the PRD's risk register plus what this plan surfaced. These need answers, not assumptions. Numbers are kept stable (tasks reference them by number) even as items resolve — resolved items stay in place, marked, rather than being renumbered or deleted.

1. **RESOLVED — 2026-09-10, against the Xcode 27.0 beta SDK. See [`docs/phase-0-findings.md`](./docs/phase-0-findings.md) §1–2 for the evidence.** Exact Foundation Models / Core AI API surface (task P0-03 🔒).

   **Answer, in two parts — the 2026-09-02 release-SDK reading was correctly scoped but pointed the wrong way, and is now superseded:**

   **(a) `CoreAI.framework` exists.** Present in `MacOSX27.0.sdk` as `@available(macOS 27.0, iOS 27.0, watchOS 27.0, tvOS 27.0, visionOS 27.0, *)`, with six SubFrameworks (`CoreAIRuntime`, `CoreAICompiler`, `CoreAICommon`, `CoreAIAsset`, `CoreAICache`, `CoreAIDelegates`). The release check found nothing because it is beta-only. **But it is a tensor/inference runtime** — `AIModel`, `InferenceFunction`, `NDArray`, `ComputeStream`, `Inputs`/`Outputs` — not an LLM API, and `CoreML.framework` still ships alongside it. Two corrections follow: the PRD's "Core AI has replaced Core ML" (§1, R5) **overstates it** — they coexist in macOS 27; and **FR-004's `CoreAIModelProvider` is mis-specified** — building text generation on `CoreAIRuntime` would mean hand-rolling tokenization, KV-cache, and sampling over NDArrays. Re-specify or drop it.

   **(b) Foundation Models *does* accept third-party models** — this is the part that reverses the provisional finding. Not under any "MLX"/"BYO-LLM" name (those greps return zero matches even in beta), but via two new public protocols, `LanguageModel` and `LanguageModelExecutor`, together with generic `LanguageModelSession.init(model: some LanguageModel, tools:, instructions:/transcript:)` overloads. `SystemLanguageModel` and the new `PrivateCloudComputeLanguageModel` are themselves just conformances. **Verified by compiling a non-Apple model warning-free under Swift 6 strict concurrency and running it on the iOS 27 simulator** — the custom executor received the framework-built `Transcript`, streamed text back through the channel, and the framework appended the result to the session.

   **Consequential and NOT yet decided — this is now the top open design question (see new question 9).** `FoundationModels.LanguageModel`/`LanguageModelExecutor` *is* the abstraction `LocalModelProvider` (FR-003/FR-004) was specified to be, and touching it at all implies a **macOS/iOS 27 deployment floor**. The PRD's R5 concern therefore stands, sharper than written. `Package.swift`'s platform floor and FR-003/FR-004 **cannot be finalized until question 9 is answered.**

2. **RESOLVED — 2026-09-02, see `docs/phase-0-findings.md` §3.** Context window size and tokenizer access. Answer: yes, both are real public API — `SystemLanguageModel.contextSize` (verified at runtime: `4096`) and `tokenCount(for:)` overloads for prompts, instructions, tools, schemas, and transcript entries. `ContextBudgeter` can budget against a real count, not an estimate — though 4096 tokens is a tight budget, which raises the *importance* of budgeting even as it resolves the *feasibility* of measuring it.
3. **RESOLVED — 2026-09-02, see `docs/phase-0-findings.md` §4.** Guardrail refusal detectability. Answer: yes, unambiguously — `LanguageModelSession.GenerationError` has distinct `.guardrailViolation(Context)` and `.refusal(Refusal, Context)` cases, verified at runtime by actually triggering one. Bonus: the same enum has `.exceededContextWindowSize(Context)`, `.rateLimited`, and `.concurrentRequests` — real typed failure modes FR-025's `AgentError` should incorporate. **Addendum 2026-09-18:** on iOS/macOS 27, `GenerationError` is deprecated and split into `LanguageModelError` (including `guardrailViolation` and `refusal`) and `LanguageModelSession.Error` (`concurrentRequests`, `transcriptMutationWhileResponding`). The answer holds structurally, but the provider must map both generations of error types, and some framework failures arrive as untyped `NSError`s. See `docs/phase-0-findings.md` §9b–c.
4. **RESOLVED — 2026-11-05, see [`docs/decisions/0009-embedding-quality-and-provider-policy.md`](./docs/decisions/0009-embedding-quality-and-provider-policy.md).** Embedding quality from `NLEmbedding` for RAG versus a small MLX model, including Core AI execution (M3-04). On the full SciFact corpus (5,183 candidates/300 queries), recall@3 is 5.00% sentence / 19.58% word average / 64.05% earlier four-bit MLX / 66.03% original MiniLM through MLX, PyTorch and Core AI. All 5,483 Core AI vectors meet raw PyTorch parity at 2.6822e-7 maximum error (fixed 1e-4 tolerance); direct unquantized MLX shows separate 0.00113 drift, so no blanket numerical-equivalence claim. The original checkpoint also passed native iPhone parity on 44 authored inputs. **Decision:** retain existing NLEmbedding API/demo wiring for local assets, the 26.4 floor and zero added runtime dependencies; make original MiniLM/Core AI the next opt-in integration candidate (M3-11). No default swap, tokenizer implementation or model download is implied. M3-04’s comparison/decision gate is complete; calibration, scale/resources and real-PDF acceptance remain M3-07, M3-08/M6-05 and M3-10. These scientific results are not application, multilingual, answerability or unseen-training-data certification. *Original question: measure NLEmbedding quality versus a small MLX embedding model before committing to RAG. The earlier correction that Core AI exists but is a tensor API remains valid; official PyTorch conversion and both host/native execution now provide concrete evidence for that path.*
5. **Permission UX ownership.** Does the SDK ship a SwiftUI confirmation sheet, or only the suspension protocol and event? Leaning toward: protocol + event required, sheet provided as an opt-in convenience in `LocalAgentKitSwiftUI`.
6. **RESOLVED — 2026-09-27, see [`docs/decisions/0005-foundation-model-tool-handback-and-lifecycle.md`](./docs/decisions/0005-foundation-model-tool-handback-and-lifecycle.md).** Model lifecycle across agents. The framework exposes no way to unload or release the system model, and `SystemLanguageModel.default` is one shared instance by construction, so no reference-counted provider is needed for it; `FoundationModelProvider.prewarm()` covers lazy loading. Reference counting is reserved for bring-your-own models (M1-PR-06). *Original question: Multiple `LocalAgent` instances in one app should not each hold a model in memory. Needs a shared, reference-counted provider — design this before v0.1 rather than retrofitting it.*
7. **RESOLVED — 2026-11-04, see [`docs/decisions/0008-audit-retention-and-export.md`](./docs/decisions/0008-audit-retention-and-export.md).** Session-only bounded SDK retention and explicit version-one JSON, metadata-only export by default; host-owned durable retention/destinations. Evidence: prior unbounded buffer/raw signatures, FR-022 scope and new retention/export tests. *Original question: Audit log retention and export format. Enterprise (Persona 3) will ask. Decide by v0.2.*
8. **NEW.** `AgentTool` vs. Foundation Models' own `Tool<Arguments, Output>` protocol (see `docs/phase-0-findings.md` §7). `AgentTool` should be designed as a wrapper/bridge to Apple's real `Tool` protocol — adding the permission tier, richer schema validation, and parallel-safety/cancellability declarations `Tool` doesn't have — rather than an independent reinvention. Affects task M1-CO-03.

9. **RESOLVED — 2026-09-26, see [`docs/decisions/0004-model-provider-seam-and-platform-floor.md`](./docs/decisions/0004-model-provider-seam-and-platform-floor.md).** Does `LocalModelProvider` survive, now that Apple ships `LanguageModel`/`LanguageModelExecutor`? **Answer: yes, as the Core-level seam, with `FoundationModelProvider` adapting to `SystemLanguageModel` and an OS 27 adapter wrapping any `LanguageModel` conformance (M1-PR-06).** The deciding evidence is that the two OS versions behave like different models — optional arguments, date guides, context recall, refusal rate, error types and session-reuse safety all differ (findings §9–§14) — and those workarounds have to live behind an abstraction we own; routing Core at `FoundationModels` directly would also break the layering rule and metric M3. **Deployment floor is final at macOS/iOS 26.4** (`tokenCount` is 26.4+), with OS 27-only API behind `#available`. FR-004's `CoreAIModelProvider` is dropped: Core AI is a tensor runtime (§1).

10. **RESOLVED — 2026-09-19, see [`docs/decisions/0001-m9-refusal-threshold.md`](./docs/decisions/0001-m9-refusal-threshold.md).** What is M9's "agreed threshold" for the guardrail refusal rate? Answer: on each OS version separately, at most 5% of sensitive-suite runs refused (typed + confirmed soft refusals), no sensitive goal refused in more than 2 of its 5 runs, and 0 control refusals. Crossing it makes R3's fallback UX v0.1 scope rather than a Phase 0 failure. Raised during P0-07, where the PRD named the metric without a number.
