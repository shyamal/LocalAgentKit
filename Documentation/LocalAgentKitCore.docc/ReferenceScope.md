# Using the API reference

Navigate the six implemented library modules, then follow a type's members for
initializers, properties, methods and nested values.

## Find the right module

| Module | Start here for |
|---|---|
| LocalAgentKitCore | Provider/tool contracts, requests, outcomes, configuration, retrieval and memory values |
| LocalAgentKitRuntime | Running agents, planners, context budgets, permissions, ingestion and audit snapshots |
| LocalAgentKitProviders | Concrete model, embedding, storage, vision and speech adapters |
| LocalAgentKitTools | Built-in tools, tool catalogs, file/document loading and notes |
| LocalAgentKitSwiftUI | Observable presentation state and confirmation/checklist views |
| LocalAgentKitTesting | Scripted models and closure-backed protocol doubles |

Every source-authored public declaration in these modules must have a nonempty
API comment. Every source-authored top-level entry also has an explicit Topics
link on its module landing page. Members and nested types are navigated through
their parents. These automated checks enforce comment presence and navigation;
they do not grade explanation quality or certify behavior.

## Read contracts before composing adapters

Start with ``AgentConfiguration`` and ``LocalModelProvider`` for the model and
network policy boundary. ``AgentTool`` and ``ToolPermission`` describe tool
execution requirements. ``AgentEvent``, ``AgentResponse`` and ``AgentError`` describe
observable progress and outcomes. Platform permission and asset availability
remain separate from agent confirmation and successful compilation.

Use the module's task guides for complete workflows, especially persistence,
multimodal input, untrusted documents and human approval. The test doubles validate
scripted control flow; their answers are not native-model quality measurements.

## Scope and stability

This reference covers the current source API candidate; see <doc:APIStability>.
The empty AppIntents product has no functional API; see <doc:AppIntentsStatus>.
The evaluation executable and standalone benchmark/probe apps are not library
reference modules. Imported and compiler-synthesized declarations are outside the
source-comment gate. A macOS symbol graph reflects this toolchain's availability;
iOS-only API shape is separately checked by the frozen API baseline, rather than
claimed covered by a macOS documentation build.

Strict DocC conversion rejects unresolved authored links. Static-route validation
checks the merged archive. Those local checks do not establish that a public
website has deployed, nor close independent security, network or privacy gates.
