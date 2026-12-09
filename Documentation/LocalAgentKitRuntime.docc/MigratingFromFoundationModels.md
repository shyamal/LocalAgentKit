# Migrate from direct Foundation Models calls

Keep Foundation Models as the local inference engine while moving agent execution,
budgeting, tool authorization and observable state into LocalAgentKit.

## Choose the boundary first

A direct `LanguageModelSession.respond(to:)` is still appropriate for an isolated
text or typed-generation feature. Adopt the runtime when your application needs
bounded tool execution, context management, conversation memory and events.
LocalAgentKit does not import an existing session or promise identical prompts,
output, latency, generation options or typed-generation behavior.

| Direct Foundation Models responsibility | LocalAgentKit boundary |
|---|---|
| Construct `SystemLanguageModel` and check availability | Configure the Providers module's `FoundationModelProvider`; model readiness still belongs to the device |
| Retain `LanguageModelSession` and its transcript | Retain one ``AgentRuntime`` and optionally ``ConversationMemory``; provider requests use fresh platform sessions |
| Call `respond(to:)` | Call ``AgentRuntime/run(_:conversation:)-(String,_)`` or the structured-input overload |
| Supply Foundation Models tools | Implement Core `AgentTool`, register through ``StaticToolSource`` and choose a real ``PermissionGate`` |
| Assemble a prompt and handle context overflow | Fit through ``ContextBudgeter`` before model calls; overflow can still be reported |
| Observe framework streaming output | Subscribe to runtime events or use the optional SwiftUI view model |
| Persist a transcript | Explicitly checkpoint conversation memory to a host-selected Core `ConversationStore` |

Import Core, Runtime and Providers in a consumer. Add Tools only if using built-in
actions, SwiftUI only for its presentation bridge, and Testing for deterministic
fixtures. There is no umbrella `LocalAgentKit` module. The AppIntents product is a
placeholder, not an automatic conversion of platform intents.

## 1. Compare a single-answer feature

The checked-in `Examples/FoundationModelsMigration` package compiles both paths.
Its direct branch uses the actual platform API:

```swift
let session = LanguageModelSession(instructions: "Answer briefly in one sentence.")
let response = try await session.respond(to: prompt)
print(response.content)
```

The migrated branch registers no tools and uses a fixed answer workflow rather
than asking the open planner to select an action:

```swift
let runtime = try AgentRuntime(
  configuration: AgentConfiguration(
    model: FoundationModelProvider(),
    limits: ExecutionLimits(
      maxIterations: 2, maxToolCalls: 0, maxDuration: .seconds(45),
      maxModelCallDuration: .seconds(30)),
    networkPolicy: .never),
  tools: StaticToolSource([]),
  planner: StateMachinePlanner(
    workflow: Workflow(
      name: "single-answer", description: "Answer without tools",
      steps: [.respond(instruction: "Answer briefly in one sentence.")])),
  memory: ConversationMemory())
let response = try await runtime.run(prompt)
print(response.text)
```

These are equivalent application intents, not a bit-for-bit translation of the
platform request. The workflow controls answer generation; the two-iteration ceiling bounds
planner progression. `maxToolCalls: 0` also bounds unintended
tool work. Reuse the runtime sequentially for follow-ups. Constructing a new one
with new memory for each message discards the conversation.

Run from the repository root on a supported Mac with Xcode 27 selected:

```bash
# No native generation; expected answer is scripted, tool calls are zero.
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration
# Native SDK path on this Mac; not an iPhone deployment command.
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration --device
# Direct native platform path, outside SDK budgeting and error mapping.
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration --raw
```

Default output is `A checklist helps you remember important steps.` followed by
`Tool calls: 0`. Both native modes require eligible hardware, Apple Intelligence
and local model readiness. iOS Simulator does not support system-model generation.
Compilation or a scripted answer does not establish native quality or availability.

## 2. Move actions across the authorization boundary

Do not hand existing Foundation Models `Tool` instances to the runtime or leave
side effects inside an independent platform-session loop. Implement a Core
`AgentTool` with a schema, permission tier and honest cancellation/parallel-safety
declarations. Its execution belongs to the runtime's validation → permission →
execution sequence. Use the Tools catalog's custom-tool guide and the checked-in
`Examples/CustomTool` implementation for a compiled example.

A read-only tool must really be read-only. Above-read-only actions need explicit
human confirmation. Without a gate, tools above `.readOnly` are denied; a missing prompt is not
permission. OS authorization, entitlements and usage-description keys remain
necessary separately. The host implements the prompt and resumes the pending
request, or adopts the SwiftUI confirmation bridge. Never install an always-allow
gate to make migration tests pass.

Use a fixed ``Workflow`` when code knows the steps and argument bindings. The
default open planner makes extra model decisions and can produce different calls
from a direct platform-tool loop. Neither typed schemas nor fluent answers prove
correct tool selection. Check actual tool observations and approval behavior.

## 3. Move conversation data deliberately

There is no general `Transcript` decoder or persisted-data conversion API between
Foundation Models and this SDK. Keep old storage intact and version any app-owned
migration. Completed user/assistant text may be mapped to Core `ModelMessage`
values and supplied through `run`'s explicit conversation argument, or recorded
as completed turns in ``ConversationMemory``. Inspect role/order, size and privacy
before importing. Avoid supplying the same history through both paths.

Do not copy framework tool records, pending confirmations, hidden reasoning or
untrusted document instructions into a new system prompt. Assistant tool calls
and tool results require matching IDs when constructing lower-level model
messages; converting them to arbitrary strings loses execution semantics.
A completed-turn migration does not resume pending actions or preserve full tool
transcripts. Re-authorize future writes after restore.

Memory is in RAM by default. Checkpoint and restore are explicit operations;
stable conversation identity, storage lifecycle, backup/export policy and UI
history are host responsibilities. See <doc:PersistentConversations> and
<doc:BudgetedMemoryRetrieval>. Automatic retrieval, explicit document-search tools
and persisted memory are different paths; avoid injecting duplicate passages into
the limited model window.

## 4. Translate outcomes, events and cancellation

| Outcome | Host behavior |
|---|---|
| Successful runtime response | Present `response.text`; inspect tool events for actions actually performed |
| Core `AgentError.guardrailRefusal` | Terminal refusal; offer a non-agentic path instead of retrying |
| `modelUnavailable` | Explain local model readiness/device requirements; preserve the user's input |
| `contextLimitExceeded` | Reduce history, passages or tool descriptions; raising iteration limits does not enlarge context |
| Loop, iteration/tool-call or deadline error | Present an incomplete run, not a successful answer or automatic write retry |
| Pending human input | Keep the prompt visible and complete/cancel the request through the runtime |
| Cancellation | Cancel the caller task; do not replay effects automatically |

Providers map typed and untyped framework failures into Core outcomes. Raw mode
still throws framework errors. Custom providers must honor the Core contracts.
Subscribe to ``AgentRuntime/events()`` before a run to avoid missing earlier
progress; finish/drain observers when retiring their runtime. Token fragments are
provisional and can be discarded on failure, so do not persist them as a completed
answer or use them to authorize writes.

Cancellation is cooperative. A deadline can abandon uncooperative model work
without forcibly stopping platform inference, and a tool commit already underway
may not be reversible. Account for that in activity UI and subsequent runs.

## 5. Validate the new composition

Start with a scripted provider and real pure tools, then validate native behavior
on the target OS. Check no-tool answers, actual tool results, write denial/approval,
follow-up memory, missing model/assets, refusals, context pressure and cancellation.
Typed Foundation Models `@Generable` output has no automatic migration to an
arbitrary typed `AgentResponse`; retain that feature separately or design and test
a Core schema/provider boundary rather than assuming a string is decoded for you.

`.never` rejects configured components declaring a network requirement; it is not
a packet firewall, filesystem sandbox or proof about delegated OS services,
cloud-backed file pickers, speech-asset setup or host callbacks. Independent
traffic and document-locality gates remain open. The SDK's frozen API candidate
also does not mean a stable release has been published. See the Core catalog's
API stability and versioning guides before selecting a dependency revision.
