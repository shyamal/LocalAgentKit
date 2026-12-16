import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitRuntime
import LocalAgentKitTools
import Testing

/// Records boundary booleans only; actual requests go to the native provider.
private actor NativeBoundaryModel: LocalModelProvider {
  private nonisolated let base = FoundationModelProvider(maxDecodingRetries: 0)
  private let canary: String
  private(set) var generationCalls = 0
  private(set) var generationSawCanary = false
  private(set) var countingSawCanary = false

  init(canary: String) { self.canary = canary }
  nonisolated var requiresNetwork: Bool { base.requiresNetwork }
  nonisolated var contextWindowTokens: Int? { base.contextWindowTokens }

  func tokenCount(for request: ModelRequest) async -> Int? {
    countingSawCanary =
      countingSawCanary
      || request.messages.contains {
        $0.content.contains(canary)
      }
    return await base.tokenCount(for: request)
  }

  func generate(request: ModelRequest) async throws -> ModelResponse {
    generationCalls += 1
    generationSawCanary = request.messages.contains { $0.content.contains(canary) }
    return try await base.generate(request: request)
  }
}

/// Opt-in native dataflow only: this does not observe filesystem/service egress.
@Suite(
  .enabled(if: ProcessInfo.processInfo.environment["LOCALAGENTKIT_NATIVE_LOCALITY_TESTS"] == "1"))
struct NativeCanaryTests {
  @Test func nativeDocumentPassageCrossesEmbeddingBudgetAndGenerationBoundaries() async throws {
    let root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
      .appendingPathComponent("lak-native-locality-" + UUID().uuidString)
    try FileManager.default.createDirectory(
      at: root, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
    defer { try? FileManager.default.removeItem(at: root) }
    let canary = "GARDEN-" + UUID().uuidString
    let original = Data(
      "Synthetic garden label: \(canary). The garden contains purple flowers.".utf8)
    let source = root.appendingPathComponent("source.txt")
    try original.write(to: source)
    let embedding = NLEmbeddingProvider()
    let queryVector = try await embedding.embed(text: "garden label")
    #expect(!queryVector.isEmpty)
    let space = "native-canary-" + UUID().uuidString
    let vectorURL = root.appendingPathComponent("vectors.store")
    let vectors = try FileVectorStore(
      url: vectorURL, embeddingSpace: space, dimensions: queryVector.count)
    try await RetrievalPipeline(embeddingProvider: embedding, vectorStore: vectors)
      .ingest(DocumentLoader.load(contentsOf: source))
    let reopened = try FileVectorStore(
      url: vectorURL, embeddingSpace: space, dimensions: queryVector.count)
    let hits = try await reopened.search(vector: queryVector, limit: 1)
    #expect(hits.first?.document.text.contains(canary) == true)
    let search = DocumentSearchTool(embeddingProvider: embedding, vectorStore: reopened, limit: 1)
    let model = NativeBoundaryModel(canary: canary)
    let memory = ConversationMemory()
    let runtime = try AgentRuntime(
      configuration: AgentConfiguration(
        model: model,
        limits: ExecutionLimits(
          maxIterations: 3, maxToolCalls: 1, maxDuration: .seconds(45),
          maxModelCallDuration: .seconds(30)), networkPolicy: .never),
      tools: StaticToolSource([search]),
      planner: StateMachinePlanner(
        workflow: Workflow(
          name: "native-canary", description: "Read a synthetic garden label",
          steps: [
            .tool(
              "read", "Search the fixture", search.name,
              ["query": .literal(.string("garden label"))], retries: 0),
            .respond(instruction: "Briefly describe the garden using the retrieved fixture."),
          ]), maxRepairs: 0), memory: memory)
    let response = try await runtime.run("Describe the synthetic garden.")
    #expect(!response.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
    #expect(response.toolCallCount == 1)
    #expect(await model.generationCalls == 1)
    #expect(await model.countingSawCanary)
    #expect(await model.generationSawCanary)
    #expect(
      await memory.history().contains { $0.role == .assistant && $0.content == response.text })
    #expect(try Data(contentsOf: source) == original)
    #expect(!FileManager.default.fileExists(atPath: root.appendingPathComponent("exports").path))
    // Native completion stays in RAM until the host explicitly checkpoints it.
    let expectedHistory = await memory.history()
    let checkpointURL = root.appendingPathComponent("native-conversation.store")
    let checkpointStore = try SwiftDataConversationStore(storage: .file(checkpointURL))
    let conversationID = UUID()
    #expect(try await checkpointStore.load(conversationID: conversationID) == nil)
    try await memory.checkpoint(
      to: checkpointStore, conversationID: conversationID, networkPolicy: .never)
    await memory.reset()
    #expect(await memory.history().isEmpty)
    // A separate store instance reads the checkpoint after RAM reset.
    let reopenedCheckpoint = try SwiftDataConversationStore(storage: .file(checkpointURL))
    let restored = try await ConversationMemory.restore(
      from: reopenedCheckpoint, conversationID: conversationID, networkPolicy: .never)
    #expect(await restored.history() == expectedHistory)
    #expect(
      await restored.history().contains { $0.role == .assistant && $0.content == response.text })
    // Conversation identity isolates records; this is not OS-account authorization.
    let otherID = UUID()
    #expect(try await reopenedCheckpoint.load(conversationID: otherID) == nil)
    let other = try await ConversationMemory.restore(
      from: reopenedCheckpoint, conversationID: otherID, networkPolicy: .never)
    #expect(await other.history().isEmpty)
    #expect(await model.generationCalls == 1)
    // Delete the logical checkpoint, then restore without reconstructing or replaying a turn.
    try await reopenedCheckpoint.delete(conversationID: conversationID)
    #expect(try await reopenedCheckpoint.load(conversationID: conversationID) == nil)
    let deleted = try await ConversationMemory.restore(
      from: reopenedCheckpoint, conversationID: conversationID, networkPolicy: .never)
    #expect(await deleted.history().isEmpty)
    #expect(await model.generationCalls == 1)
    #expect(!FileManager.default.fileExists(atPath: root.appendingPathComponent("exports").path))
    // Explicit source deletion does not delete a derived vector snapshot.
    try FileManager.default.removeItem(at: source)
    let afterDeletion = try FileVectorStore(
      url: vectorURL, embeddingSpace: space, dimensions: queryVector.count)
    #expect(
      try await afterDeletion.search(vector: queryVector, limit: 1).first?.document.text.contains(
        canary) == true)
  }
}
