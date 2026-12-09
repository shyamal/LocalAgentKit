# ``LocalAgentKitCore``

Framework-independent contracts and values shared by the agent runtime and adapters.

## Overview

Core has no dependency on the concrete Apple frameworks. Implement its protocols
to swap a model, embedding backend, or memory store without changing the loop.
Every protocol has a test counterpart in LocalAgentKitTesting.

## Topics

### Recorded audio

- ``AudioInput``
- ``SpeechRecognizer``
- ``SpeechSynthesizer``
- ``AudioOutput``

### Image analysis

- ``VisionProvider``
- ``ImageInput``
- ``VisionResult``
- ``VisionClassification``
- ``VisionTextObservation``
- ``VisionBoundingBox``
- ``VisionObjectObservation``
- ``VisionDocumentObservation``
- ``VisionDocumentTable``
- ``VisionDocumentCell``

### Thermal admission and context caps

- ``AgentThermalState``
- ``ThermalStateSource``
- ``ThermalPolicy``
- ``ThermalStatus``

### Diagnostic intervals

- ``RuntimeInstrumentation``
- ``RuntimeTraceEvent``
- ``RuntimeOperation``
- ``NoOpRuntimeInstrumentation``

### Architecture

- <doc:ReferenceScope>

- <doc:ExecutionAndPermissions>
- <doc:AppIntentsStatus>


### Model and configuration

- ``LocalModelProvider``
- ``ModelRequest``
- ``ModelResponse``
- ``AgentConfiguration``
- ``ExecutionLimits``

### Tool contracts

- ``AgentTool``
- ``ToolSchema``
- ``ToolPermission``
- ``ToolCall``
- ``ToolObservation``
- ``ContactSearching``
- ``ContactSummary``
- ``DeviceCapability``

### Retrieval and memory

- ``RetrievalConfiguration``
- <doc:RetrievalSelection>
- ``IngestionProgress``
- ``Chunker``
- ``ChunkerConfiguration``
- <doc:StructuralChunking>
- ``EmbeddingProvider``
- ``VectorStore``
- ``MemoryStore``
- ``MemoryQuery``
- ``MemoryRetrievalConfiguration``
- ``SemanticMemory``
- ``EpisodicMemory``
- <doc:PastEventsAndActions>
- <doc:DurableFactsAndPreferences>
- ``ConversationStore``
- ``ConversationSnapshot``
- ``WorkingMemory``

### Observable outcomes

- ``AgentEvent``
- ``AgentError``

### Package lifecycle

- <doc:VersioningAndDeprecation>
- <doc:APIStability>

### Inputs and results

- ``AgentInput``
- ``AgentInputLimits``
- ``AgentResponse``
- ``AgentPlan``
- ``PlanStep``
- ``ContextUtilization``
- ``GuardrailRefusal``
- ``TimeoutScope``

### Policies and configuration

- ``NetworkPolicy``
- ``SecurityPolicy``
- ``PlannerChoice``
- ``LoopDetectionConfiguration``
- ``ConfigurationIssue``

### Tool arguments and values

- ``ToolArguments``
- ``ToolDescriptor``
- ``ToolParameter``
- ``ToolParameterType``
- ``ToolResult``
- ``ArgumentViolation``
- ``JSONValue``

### Document pipeline and stored values

- ``Document``
- ``DocumentChunk``
- ``EmbeddedDocument``
- ``DocumentLoader``
- ``RetrievalPipeline``
- ``SearchResult``
- ``Memory``
- ``ModelMessage``
