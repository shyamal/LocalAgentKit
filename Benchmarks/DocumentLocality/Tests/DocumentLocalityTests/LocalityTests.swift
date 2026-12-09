import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitRuntime
import LocalAgentKitTools
import Testing

private enum FixtureFailure: Error { case outsideRoot }

private struct Fixture {
  let root: URL
  let canary = "LOCALITY-" + UUID().uuidString
  init() throws {
    root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent(
      "lak-locality-" + UUID().uuidString)
    try FileManager.default.createDirectory(
      at: root, withIntermediateDirectories: false,
      attributes: [.posixPermissions: 0o700])
  }
  func remove() { try? FileManager.default.removeItem(at: root) }
  func inventory() throws -> [String: Data] {
    let enumerator = FileManager.default.enumerator(
      at: root, includingPropertiesForKeys: [.isRegularFileKey])!
    var result: [String: Data] = [:]
    for case let url as URL in enumerator {
      if try url.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
        let components = url.resolvingSymlinksInPath().pathComponents
        guard components.starts(with: root.pathComponents) else { throw FixtureFailure.outsideRoot }
        let relative = components.dropFirst(root.pathComponents.count).joined(separator: "/")
        result[relative] = try Data(contentsOf: url)
      }
    }
    return result
  }
}
private actor RecordingEmbedding: EmbeddingProvider {
  private(set) var texts: [String] = []
  func embed(text: String) async throws -> [Float] {
    texts.append(text)
    return [1, 0]
  }
}
private actor RecordingModel: LocalModelProvider {
  let answer: String
  let requiresNetwork: Bool
  private(set) var requests: [ModelRequest] = []
  init(answer: String, requiresNetwork: Bool = false) {
    self.answer = answer
    self.requiresNetwork = requiresNetwork
  }
  func generate(request: ModelRequest) async throws -> ModelResponse {
    requests.append(request)
    return .text(answer)
  }
}
private struct TestGate: PermissionGate {
  let approved: Bool
  func decide(for call: ToolCall, tool: ToolDescriptor) async -> PermissionDecision {
    approved ? .approved : .denied
  }
}
private func noteRuntime(_ fixture: Fixture, approved: Bool, model: RecordingModel) throws
  -> AgentRuntime
{
  let tool = CreateNoteTool(
    store: NoteStore(directory: fixture.root.appendingPathComponent("notes")))
  let workflow = Workflow(
    name: "save", description: "Synthetic canary save",
    steps: [
      .tool(
        "note", "Save synthetic note", tool.name,
        ["title": .literal(.string("Synthetic note")), "body": .literal(.string(fixture.canary))],
        retries: 0),
      .respond(instruction: "Acknowledge the save."),
    ])
  return try AgentRuntime(
    configuration: AgentConfiguration(model: model, networkPolicy: .never),
    tools: StaticToolSource([tool]),
    planner: StateMachinePlanner(workflow: workflow, maxRepairs: 0),
    gate: TestGate(approved: approved))
}

@Suite struct DocumentLocalityTests {
  @Test func documentCanaryReachesLocalVectorStoreModelEventsAndMemory() async throws {
    let fixture = try Fixture()
    defer { fixture.remove() }
    let source = fixture.root.appendingPathComponent("source.txt")
    let original = Data("Synthetic garden document: \(fixture.canary)".utf8)
    try original.write(to: source)
    let embedding = RecordingEmbedding()
    let vectorURL = fixture.root.appendingPathComponent("vectors.store")
    let store = try FileVectorStore(
      url: vectorURL, embeddingSpace: "synthetic-locality-v1", dimensions: 2)
    try await RetrievalPipeline(embeddingProvider: embedding, vectorStore: store).ingest(
      DocumentLoader.load(contentsOf: source))
    let search = DocumentSearchTool(embeddingProvider: embedding, vectorStore: store, limit: 1)
    let model = RecordingModel(answer: fixture.canary)
    let memory = ConversationMemory()
    let workflow = Workflow(
      name: "read", description: "Read synthetic source",
      steps: [
        .tool(
          "read", "Search fixture", search.name, ["query": .literal(.string("garden"))], retries: 0),
        .respond(instruction: "Quote the matching fixture marker."),
      ])
    let runtime = try AgentRuntime(
      configuration: AgentConfiguration(model: model, networkPolicy: .never),
      tools: StaticToolSource([search]),
      planner: StateMachinePlanner(workflow: workflow, maxRepairs: 0), memory: memory)
    let events = await runtime.events()
    let observed = Task {
      var found = false
      for await event in events {
        if case .toolCompleted(let result) = event, result.text.contains(fixture.canary) {
          found = true
        }
        if case .completed = event { return found }
      }
      return found
    }
    defer { observed.cancel() }
    _ = try await runtime.run("Read my synthetic garden document")
    #expect(await observed.value)
    #expect(
      await model.requests.flatMap(\.messages).contains { $0.content.contains(fixture.canary) })
    #expect(await embedding.texts.contains { $0.contains(fixture.canary) })
    #expect(await memory.history().contains { $0.content.contains(fixture.canary) })
    #expect(try Data(contentsOf: source) == original)
    #expect(
      !FileManager.default.fileExists(atPath: fixture.root.appendingPathComponent("exports").path))
    // Deleting the source is not deletion of explicitly persisted derived copies.
    try FileManager.default.removeItem(at: source)
    let reopened = try FileVectorStore(
      url: vectorURL, embeddingSpace: "synthetic-locality-v1", dimensions: 2)
    #expect(
      try await reopened.search(vector: [1, 0], limit: 1).first?.document.text.contains(
        fixture.canary) == true)
  }

  @Test func deniedSaveWritesNeitherNoteNorSensitiveAuditEntry() async throws {
    let fixture = try Fixture()
    defer { fixture.remove() }
    let model = RecordingModel(answer: "Unused")
    let runtime = try noteRuntime(fixture, approved: false, model: model)
    let before = try fixture.inventory()
    await #expect(throws: AgentError.permissionDenied(tool: "create_note")) {
      _ = try await runtime.run("Save the synthetic note")
    }
    #expect(try fixture.inventory() == before)
    #expect(await runtime.auditEntries().isEmpty)
    #expect(await model.requests.isEmpty)
  }

  @Test func approvedLocalSaveAndArgumentExportAreSeparateExplicitActions() async throws {
    let fixture = try Fixture()
    defer { fixture.remove() }
    let runtime = try noteRuntime(fixture, approved: true, model: RecordingModel(answer: "Saved."))
    _ = try await runtime.run("Save the synthetic note")
    let store = NoteStore(directory: fixture.root.appendingPathComponent("notes"))
    #expect(try await store.all().first?.body == fixture.canary)
    let before = try fixture.inventory()
    let metadataOnly = try await runtime.exportAuditJSON()
    let withArguments = try await runtime.exportAuditJSON(includeArguments: true)
    #expect(!String(decoding: metadataOnly, as: UTF8.self).contains(fixture.canary))
    #expect(String(decoding: withArguments, as: UTF8.self).contains(fixture.canary))
    // Export API returns bytes; it chooses no destination.
    #expect(try fixture.inventory() == before)
    let destination = fixture.root.appendingPathComponent("exports")
    try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: false)
    let exportURL = destination.appendingPathComponent("explicit-audit.json")
    try withArguments.write(to: exportURL)
    #expect(try Data(contentsOf: exportURL) == withArguments)
    #expect(try fixture.inventory().keys.contains("exports/explicit-audit.json"))
  }

  @Test func conversationPersistenceRequiresCheckpointAndResetIsNotDiskDeletion() async throws {
    let fixture = try Fixture()
    defer { fixture.remove() }
    let store = try SwiftDataConversationStore(
      storage: .file(fixture.root.appendingPathComponent("conversation.store")))
    let id = UUID()
    let memory = ConversationMemory()
    await memory.recordTurn(goal: "Synthetic question", answer: fixture.canary)
    #expect(try await store.load(conversationID: id) == nil)
    try await memory.checkpoint(to: store, conversationID: id, networkPolicy: .never)
    #expect(
      try await store.load(conversationID: id)?.messages.contains {
        $0.content.contains(fixture.canary)
      } == true)
    await memory.reset()
    #expect(await memory.history().isEmpty)
    #expect(try await store.load(conversationID: id) != nil)
    try await store.delete(conversationID: id)
    // Logical deletion only, not secure erasure.
    #expect(try await store.load(conversationID: id) == nil)
  }
}

private actor DeclaredRemoteConversationStore: ConversationStore {
  let requiresNetwork = true
  private(set) var calls = 0
  func load(conversationID: UUID) async throws -> ConversationSnapshot? {
    calls += 1
    return nil
  }
  func save(_ snapshot: ConversationSnapshot) async throws { calls += 1 }
  func delete(conversationID: UUID) async throws { calls += 1 }
}
extension DocumentLocalityTests {
  @Test func declaredRemoteCheckpointAndModelAreRejectedBeforeReceivingContent() async throws {
    let remote = DeclaredRemoteConversationStore()
    let memory = ConversationMemory()
    await memory.recordTurn(goal: "Synthetic", answer: "LOCALITY-" + UUID().uuidString)
    await #expect(
      throws: AgentError.invalidConfiguration(
        .networkRequiredButForbidden(component: "conversationStore"))
    ) {
      try await memory.checkpoint(to: remote, conversationID: UUID(), networkPolicy: .never)
    }
    await #expect(
      throws: AgentError.invalidConfiguration(
        .networkRequiredButForbidden(component: "conversationStore"))
    ) {
      _ = try await ConversationMemory.restore(
        from: remote, conversationID: UUID(), networkPolicy: .never)
    }
    #expect(await remote.calls == 0)
    let model = RecordingModel(answer: "Unused", requiresNetwork: true)
    #expect(
      throws: AgentError.invalidConfiguration(.networkRequiredButForbidden(component: "model"))
    ) {
      _ = try AgentRuntime(
        configuration: AgentConfiguration(model: model, networkPolicy: .never),
        tools: StaticToolSource([]))
    }
    #expect(await model.requests.isEmpty)
  }
}

extension DocumentLocalityTests {
  @Test func remoteURLsAreRejectedByLocalStoresBeforeOpeningThem() async throws {
    let remote = URL(string: "https://example.invalid/synthetic-store")!
    #expect(throws: AgentError.retrievalFailure("Invalid local vector store configuration")) {
      _ = try FileVectorStore(url: remote, embeddingSpace: "synthetic", dimensions: 2)
    }
    #expect(throws: AgentError.memoryFailure("Storage URL must be a file URL.")) {
      _ = try SwiftDataConversationStore(storage: .file(remote))
    }
    let notes = NoteStore(url: remote)
    await #expect(throws: AgentError.memoryFailure("Note storage URL must be a file URL.")) {
      _ = try await notes.all()
    }
  }
}
