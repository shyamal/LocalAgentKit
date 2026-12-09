import Darwin
import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitRuntime
import LocalAgentKitTools

private enum ProbeFailure: Error { case protocolFailure, socketFailure, incomplete }
private struct Event: Codable {
  let schemaVersion: Int
  let runID: String
  let pid: Int32
  let kind: String
  let phase: String?
  let wallSeconds: Double
  let uptimeSeconds: Double
  let status: String?
  let turns: Int?
}
private func emit(
  _ kind: String, runID: String, phase: String? = nil, status: String? = nil, turns: Int? = nil
) throws {
  let event = Event(
    schemaVersion: 1, runID: runID, pid: getpid(), kind: kind, phase: phase,
    wallSeconds: Date().timeIntervalSince1970, uptimeSeconds: ProcessInfo.processInfo.systemUptime,
    status: status, turns: turns)
  var data = try JSONEncoder().encode(event)
  data.append(10)
  try FileHandle.standardOutput.write(contentsOf: data)
}
/// Controls use only loopback UDP. No DNS or external endpoint is involved.
private func control(ipv6: Bool) throws {
  let fd = socket(ipv6 ? AF_INET6 : AF_INET, SOCK_DGRAM, IPPROTO_UDP)
  guard fd >= 0 else { throw ProbeFailure.socketFailure }
  defer { close(fd) }
  let payload: [UInt8] = [76, 65, 75, 45, 67, 79, 78, 84, 82, 79, 76]
  let sent: Int
  if ipv6 {
    var address = sockaddr_in6()
    address.sin6_len = UInt8(MemoryLayout<sockaddr_in6>.size)
    address.sin6_family = sa_family_t(AF_INET6)
    address.sin6_port = UInt16(9).bigEndian
    guard inet_pton(AF_INET6, "::1", &address.sin6_addr) == 1 else {
      throw ProbeFailure.socketFailure
    }
    sent = withUnsafePointer(to: &address) {
      $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
        sendto(fd, payload, payload.count, 0, $0, socklen_t(MemoryLayout<sockaddr_in6>.size))
      }
    }
  } else {
    var address = sockaddr_in()
    address.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
    address.sin_family = sa_family_t(AF_INET)
    address.sin_port = UInt16(9).bigEndian
    guard inet_pton(AF_INET, "127.0.0.1", &address.sin_addr) == 1 else {
      throw ProbeFailure.socketFailure
    }
    sent = withUnsafePointer(to: &address) {
      $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
        sendto(fd, payload, payload.count, 0, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
      }
    }
  }
  guard sent == payload.count else { throw ProbeFailure.socketFailure }
}
private func workload() async throws {
  let embedding = NLEmbeddingProvider()
  let store = InMemoryVectorStore()
  let retrieval = RetrievalPipeline(embeddingProvider: embedding, vectorStore: store)
  try await retrieval.ingest(
    DocumentLoader.load(text: "The sample garden has four flower pots.", title: "Synthetic garden"))
  guard !(try await retrieval.retrieve(for: "sample garden", limit: 1)).isEmpty else {
    throw ProbeFailure.incomplete
  }
  let workflow = Workflow(
    name: "arithmetic", description: "Synthetic offline arithmetic",
    steps: [
      .tool(
        "sum", "Add two and two", "calculate", ["expression": .literal(.string("2 + 2"))],
        retries: 0),
      .respond(instruction: "State the calculated result in one short sentence."),
    ])
  let runtime = try AgentRuntime(
    configuration: AgentConfiguration(
      model: FoundationModelProvider(maxDecodingRetries: 0), embedding: embedding,
      vectorStore: store,
      limits: ExecutionLimits(
        maxIterations: 4, maxToolCalls: 2, maxDuration: .seconds(30),
        maxModelCallDuration: .seconds(20)), networkPolicy: .never),
    tools: StaticToolSource([CalculatorTool()]),
    planner: StateMachinePlanner(workflow: workflow, maxRepairs: 0), memory: ConversationMemory())
  let events = await runtime.events()
  let observer = Task {
    for await event in events {
      if case .clarificationRequested = event { await runtime.cancelCurrentRun() }
    }
  }
  defer { observer.cancel() }
  for goal in [
    "Calculate two plus two.", "Calculate two plus two again using the same conversation.",
  ] {
    let result = try await runtime.run(goal)
    guard result.toolCallCount == 1,
      !result.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    else { throw ProbeFailure.incomplete }
  }
}
@main private struct Main {
  static func main() async {
    guard geteuid() != 0, CommandLine.arguments.count == 2,
      let id = UUID(uuidString: CommandLine.arguments[1])
    else { exit(2) }
    let runID = id.uuidString
    do {
      try emit("ready", runID: runID)
      for phase in ["before4", "before6", "workload", "after4", "after6"] {
        guard readLine() == phase else { throw ProbeFailure.protocolFailure }
        try emit("phaseStarted", runID: runID, phase: phase)
        do {
          if phase == "workload" {
            try await workload()
          } else {
            try control(ipv6: phase.hasSuffix("6"))
          }
          try emit(
            "phaseEnded", runID: runID, phase: phase, status: "completed",
            turns: phase == "workload" ? 2 : nil)
        } catch {
          try emit("phaseEnded", runID: runID, phase: phase, status: "failed")
          exit(1)
        }
      }
      guard readLine() == "finish" else { throw ProbeFailure.protocolFailure }
      try emit("finished", runID: runID)
    } catch { exit(1) }
  }
}
