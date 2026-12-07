import Foundation

struct ResourceSnapshot: Codable, Sendable {
  let thermal: String
  let batteryLevel: Double?
  let batteryState: String
  let lowPowerMode: Bool
  let footprintBytes: UInt64?
  let foreground: Bool
  let brightness: Double?
}
struct SessionMetrics: Codable, Sendable {
  let turns: Int
  let tools: Int
  let modelCalls: Int
  let approvals: Int
  let retrieved: Bool
  let checklist: Bool
  let saved: Bool
}
struct ResourceEvent: Codable, Sendable {
  let schemaVersion: Int
  let runID: UUID
  let sequence: Int
  let kind: String
  let elapsedSeconds: Double
  let phase: String?
  let snapshot: ResourceSnapshot?
  let session: SessionMetrics?
  let latencySeconds: Double?
  let metadata: [String: String]?
}
enum ProbeFailure: Error { case invalidPlan, interrupted, thermal, incompleteSession }

/// Serializes timestamps and file writes from the concurrent sampler and workload.
actor ResourceLog {
  let runID: UUID
  private let file: FileHandle
  private let start = ProcessInfo.processInfo.systemUptime
  private var sequence = 0
  init(url: URL, runID: UUID) throws {
    self.runID = runID
    try Data().write(to: url, options: .withoutOverwriting)
    file = try FileHandle(forWritingTo: url)
  }
  func write(
    _ kind: String, phase: String? = nil, snapshot: ResourceSnapshot? = nil,
    session: SessionMetrics? = nil, latency: Double? = nil, metadata: [String: String]? = nil
  ) throws {
    let event = ResourceEvent(
      schemaVersion: 1, runID: runID, sequence: sequence, kind: kind,
      elapsedSeconds: ProcessInfo.processInfo.systemUptime - start, phase: phase,
      snapshot: snapshot, session: session, latencySeconds: latency, metadata: metadata)
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    var bytes = try encoder.encode(event)
    bytes.append(10)
    try file.write(contentsOf: bytes)
    sequence += 1
  }
  func close() throws {
    try file.synchronize()
    try file.close()
  }
}
struct ResourceProbe: Sendable {
  static let phases = ["idle", "agent1", "agent2", "agent3"]
  func run(
    seconds: Double, interval: Double = 1, log: ResourceLog,
    sample: @escaping @Sendable () async -> ResourceSnapshot,
    operation: @escaping @Sendable () async throws -> SessionMetrics
  ) async throws {
    guard seconds.isFinite, seconds > 0, seconds <= 300,
      interval.isFinite, interval > 0, interval <= 1
    else { throw ProbeFailure.invalidPlan }
    do {
      for phase in Self.phases {
        try Task.checkCancellation()
        let initial = await sample()
        try Self.check(initial)
        try await log.write("phaseStarted", phase: phase, snapshot: initial)
        let deadline = ProcessInfo.processInfo.systemUptime + seconds
        try await withThrowingTaskGroup(of: Void.self) { group in
          group.addTask {
            while true {
              try Task.checkCancellation()
              let value = await sample()
              try await log.write("sample", phase: phase, snapshot: value)
              try Self.check(value)
              try await Task.sleep(for: .seconds(interval))
            }
          }
          group.addTask {
            if phase == "idle" {
              try await Task.sleep(for: .seconds(seconds))
              return
            }
            repeat {
              try Task.checkCancellation()
              let start = ProcessInfo.processInfo.systemUptime
              let metrics = try await operation()
              guard metrics.turns == 4, metrics.tools == 3, metrics.modelCalls >= 5,
                metrics.approvals == 1, metrics.retrieved, metrics.checklist, metrics.saved
              else { throw ProbeFailure.incompleteSession }
              try await log.write(
                "session", phase: phase, session: metrics,
                latency: ProcessInfo.processInfo.systemUptime - start)
              if ProcessInfo.processInfo.systemUptime < deadline {
                try await Task.sleep(for: .seconds(1))
              }
            } while ProcessInfo.processInfo.systemUptime < deadline
          }
          // The monitor never completes normally. Drain cancellation before closing the phase.
          do {
            _ = try await group.next()
            group.cancelAll()
            while !group.isEmpty {
              do { _ = try await group.next() } catch is CancellationError {}
            }
          } catch {
            group.cancelAll()
            throw error
          }
        }
        try Task.checkCancellation()
        let closing = await sample()
        try Self.check(closing)
        try await log.write("phaseEnded", phase: phase, snapshot: closing)
      }
      try Task.checkCancellation()
      try await log.write("finished")
    } catch {
      try await log.write(
        error is CancellationError || Task.isCancelled ? "cancelled" : "interrupted",
        metadata: (error as? SessionFailure).map {
          ["failedTurn": $0.turn, "failureCategory": $0.category]
        })
      throw error
    }
  }
  static func check(_ snapshot: ResourceSnapshot) throws {
    try Task.checkCancellation()
    guard snapshot.foreground else { throw ProbeFailure.interrupted }
    guard ["nominal", "fair", "serious"].contains(snapshot.thermal) else {
      throw ProbeFailure.thermal
    }
  }
}
