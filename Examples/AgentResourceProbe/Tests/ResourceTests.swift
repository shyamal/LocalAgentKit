import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitRuntime
import LocalAgentKitTools
import Testing

@testable import AgentResourceChecks

private let healthy = ResourceSnapshot(
  thermal: "nominal", batteryLevel: 0.7, batteryState: "unplugged", lowPowerMode: false,
  footprintBytes: 100, foreground: true, brightness: 0.5)
private let complete = SessionMetrics(
  turns: 4, tools: 3, modelCalls: 5, approvals: 1, retrieved: true, checklist: true, saved: true)
private func temporaryLog() throws -> (URL, ResourceLog) {
  let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
  return (url, try ResourceLog(url: url, runID: UUID()))
}
@Test func samplerRunsDuringWorkAndPhasesDrainBeforeClosing() async throws {
  let (url, log) = try temporaryLog()
  defer { try? FileManager.default.removeItem(at: url) }
  try await log.write("started")
  try await ResourceProbe().run(
    seconds: 0.025, interval: 0.005, log: log, sample: { healthy },
    operation: {
      try await Task.sleep(for: .milliseconds(35))
      return complete
    })
  try await log.close()
  let events = try String(contentsOf: url, encoding: .utf8).split(separator: "\n").map {
    try JSONDecoder().decode(ResourceEvent.self, from: Data($0.utf8))
  }
  #expect(events.map(\.sequence) == Array(events.indices))
  #expect(events.last?.kind == "finished")
  #expect(events.filter { $0.kind == "session" }.count == 3)
  var active: String?
  var samples = 0
  for event in events {
    if event.kind == "phaseStarted" {
      #expect(active == nil)
      active = event.phase
      samples = 0
    }
    if event.kind == "sample" {
      #expect(active == event.phase)
      samples += 1
    }
    if event.kind == "phaseEnded" {
      #expect(samples > 1)
      #expect(active == event.phase)
      active = nil
    }
  }
  #expect(active == nil)
}
@Test func interruptedSnapshotsCannotFinish() async throws {
  for value in [
    ResourceSnapshot(
      thermal: "critical", batteryLevel: nil, batteryState: "unknown", lowPowerMode: false,
      footprintBytes: nil, foreground: true, brightness: nil),
    ResourceSnapshot(
      thermal: "unknown", batteryLevel: nil, batteryState: "unknown", lowPowerMode: false,
      footprintBytes: nil, foreground: true, brightness: nil),
    ResourceSnapshot(
      thermal: "nominal", batteryLevel: nil, batteryState: "unknown", lowPowerMode: false,
      footprintBytes: nil, foreground: false, brightness: nil),
  ] {
    let (url, log) = try temporaryLog()
    defer { try? FileManager.default.removeItem(at: url) }
    await #expect(throws: (any Error).self) {
      try await ResourceProbe().run(
        seconds: 0.01, log: log, sample: { value }, operation: { complete })
    }
    try await log.close()
    let text = try String(contentsOf: url, encoding: .utf8)
    #expect(text.contains("interrupted"))
    #expect(!text.contains("finished"))
  }
}
@Test func incompleteSessionsAbortProtocol() async throws {
  let (url, log) = try temporaryLog()
  defer { try? FileManager.default.removeItem(at: url) }
  await #expect(throws: (any Error).self) {
    try await ResourceProbe().run(
      seconds: 0.01, interval: 0.005, log: log, sample: { healthy },
      operation: {
        SessionMetrics(
          turns: 4, tools: 3, modelCalls: 5, approvals: 1, retrieved: false, checklist: true,
          saved: true)
      })
  }
  try await log.close()
  #expect(try !String(contentsOf: url, encoding: .utf8).contains("finished"))
}
@Test func fixtureGateRejectsOtherWrites() async throws {
  let state = FixtureState()
  let tool = FixtureSave(state: state)
  #expect(
    await state.decide(for: ToolCall(id: "a", name: "real_notes"), tool: ToolDescriptor(tool))
      == .denied)
  #expect(await state.approvals == 0)
  await #expect(throws: (any Error).self) { try await state.save("wrong content") }
  #expect(await state.saved == false)
}

private actor FixtureModel: LocalModelProvider {
  var answers = 0
  func generate(request: ModelRequest) async throws -> ModelResponse {
    if request.tools.contains(where: { $0.name == "provide_save_fixture_note_arguments" }) {
      return .toolCall(
        ToolCall(
          id: "fixture", name: "provide_save_fixture_note_arguments",
          arguments: ToolArguments([
            "body": .string(
              "Bring blue watering can. Water seedlings. Check soil. Label pots.")
          ])))
    }
    answers += 1
    // Prove later turns actually receive the earlier conversation.
    if answers >= 2 {
      #expect(request.messages.map(\.content).joined().contains("Community garden"))
    }
    return .text(
      "Community garden: prepare blue watering can. Review agenda. Assign owners. Record next steps."
    )
  }
}
private struct FixtureEmbedding: EmbeddingProvider {
  func embed(text: String) async throws -> [Float] { [1, 0] }
}
@Test func fourTurnsUseMemoryRetrievalAndFixturePermission() async throws {
  let embedding = FixtureEmbedding()
  let store = InMemoryVectorStore()
  try await RetrievalPipeline(embeddingProvider: embedding, vectorStore: store).ingest(
    DocumentLoader.load(text: "Community garden needs the blue watering can.", title: "Fixture"))
  let metrics = try await AgentSession(
    model: FixtureModel(),
    search: DocumentSearchTool(
      embeddingProvider: embedding, vectorStore: store, limit: 1), thermal: nil
  ).run()
  #expect(metrics.turns == 4)
  #expect(metrics.tools == 3)
  #expect(metrics.modelCalls == 5)
  #expect(metrics.approvals == 1)
  #expect(metrics.retrieved && metrics.checklist && metrics.saved)
}

private actor DeterioratingSamples {
  var active = false
  func markActive() { active = true }
  func take() -> ResourceSnapshot {
    if !active { return healthy }
    return ResourceSnapshot(
      thermal: "critical", batteryLevel: 0.7, batteryState: "unplugged",
      lowPowerMode: false, footprintBytes: 100, foreground: true, brightness: 0.5)
  }
}
@Test func criticalSampleCancelsAnInflightOperation() async throws {
  let (url, log) = try temporaryLog()
  defer { try? FileManager.default.removeItem(at: url) }
  // Become critical only after the workload has started.
  let samples = DeterioratingSamples()
  await #expect(throws: (any Error).self) {
    try await ResourceProbe().run(
      seconds: 0.002, interval: 0.005, log: log,
      sample: { await samples.take() },
      operation: {
        await samples.markActive()
        try await Task.sleep(for: .seconds(30))
        return complete
      })
  }
  try await log.close()
  let text = try String(contentsOf: url, encoding: .utf8)
  #expect(text.contains("interrupted"))
  #expect(!text.contains("finished"))
}
@Test func cancellationDrainsMonitorWithoutAFinishedRecord() async throws {
  let (url, log) = try temporaryLog()
  defer { try? FileManager.default.removeItem(at: url) }
  let task = Task {
    try await ResourceProbe().run(
      seconds: 30, interval: 0.005, log: log,
      sample: { healthy }, operation: { complete })
  }
  try await Task.sleep(for: .milliseconds(10))
  task.cancel()
  await #expect(throws: (any Error).self) { try await task.value }
  try await log.close()
  let events = try String(contentsOf: url, encoding: .utf8).split(separator: "\n").map {
    try JSONDecoder().decode(ResourceEvent.self, from: Data($0.utf8))
  }
  #expect(events.last?.kind == "cancelled")
  #expect(!events.contains { $0.kind == "finished" })
}

private actor RefusingModel: LocalModelProvider {
  let refusalCall: Int
  private(set) var calls = 0
  let base = FixtureModel()
  init(refusalCall: Int) { self.refusalCall = refusalCall }
  func generate(request: ModelRequest) async throws -> ModelResponse {
    calls += 1
    if calls == refusalCall { return .refused(GuardrailRefusal(explanation: "synthetic refusal")) }
    return try await base.generate(request: request)
  }
}
@Test func refusalsIdentifyTheTurnAndAreNeverRetried() async throws {
  let embedding = FixtureEmbedding()
  let store = InMemoryVectorStore()
  try await RetrievalPipeline(embeddingProvider: embedding, vectorStore: store).ingest(
    DocumentLoader.load(text: "Community garden needs the blue watering can.", title: "Fixture"))
  let goals = [
    "Read synthetic meeting", "Find synthetic notes", "Create synthetic checklist",
    "Save synthetic checklist",
  ]
  for (index, goal) in goals.enumerated() {
    let model = RefusingModel(refusalCall: index + 1)
    do {
      _ = try await AgentSession(
        model: model,
        search: DocumentSearchTool(
          embeddingProvider: embedding, vectorStore: store, limit: 1), thermal: nil
      ).run()
      Issue.record("A refused turn must stop the session")
    } catch let failure as SessionFailure {
      #expect(failure.turn == goal)
      #expect(failure.category == "guardrailRefusal")
      #expect(!failure.description.contains("synthetic refusal"))
    }
    #expect(await model.calls == index + 1)
  }
}
@Test func guardrailTerminalRecordsNoPromptOrResponseText() async throws {
  let (url, log) = try temporaryLog()
  defer { try? FileManager.default.removeItem(at: url) }
  await #expect(throws: SessionFailure.self) {
    try await ResourceProbe().run(
      seconds: 0.002, interval: 0.001, log: log,
      sample: { healthy },
      operation: {
        throw SessionFailure.wrap(
          AgentError.guardrailRefusal(GuardrailRefusal(explanation: "private error text")),
          turn: "Find synthetic notes")
      })
  }
  try await log.close()
  let text = try String(contentsOf: url, encoding: .utf8)
  let terminal = try JSONDecoder().decode(
    ResourceEvent.self, from: Data(text.split(separator: "\n").last!.utf8))
  #expect(terminal.kind == "interrupted")
  #expect(terminal.metadata?["failedTurn"] == "Find synthetic notes")
  #expect(terminal.metadata?["failureCategory"] == "guardrailRefusal")
  #expect(!text.contains("private error text"))
  #expect(!text.contains("finished"))
}
