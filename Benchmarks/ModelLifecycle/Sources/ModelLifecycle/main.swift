import Darwin
import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders

private struct Sample: Encodable {
  let index: Int
  let milliseconds: Double
  let status: String
  let error: String?
  let footprintBytes: UInt64?
  let thermal: String
}
private struct Report: Encodable {
  let schemaVersion = 1
  let mode: String
  var constructionMilliseconds: Double?
  var prewarmDispatchMilliseconds: Double?
  var firstValidResponseFromConstructionMilliseconds: Double?
  let prewarmWaitMilliseconds: Int
  var samples: [Sample] = []
  let openingFootprintBytes: UInt64?
  var afterProviderScopeFootprintBytes: UInt64?
  let unloadSupported = false
  let unloadMilliseconds: Double? = nil
}

func milliseconds(_ duration: Duration) -> Double {
  let value = duration.components
  return Double(value.seconds) * 1000 + Double(value.attoseconds) / 1e15
}
private func elapsed(_ start: ContinuousClock.Instant) -> Double {
  milliseconds(start.duration(to: .now))
}
private func footprint() -> UInt64? {
  var info = task_vm_info_data_t()
  var count = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size) / 4
  let result = withUnsafeMutablePointer(to: &info) {
    $0.withMemoryRebound(to: integer_t.self, capacity: Int(count)) {
      task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), $0, &count)
    }
  }
  return result == KERN_SUCCESS ? info.phys_footprint : nil
}
private func thermal() -> String {
  switch ProcessInfo.processInfo.thermalState {
  case .nominal: "nominal"
  case .fair: "fair"
  case .serious: "serious"
  case .critical: "critical"
  @unknown default: "unknown"
  }
}

private func measureProvider(_ report: inout Report, count: Int) async {
  let start = ContinuousClock.now
  let provider = FoundationModelProvider(maxDecodingRetries: 0)
  report.constructionMilliseconds = elapsed(start)
  if report.mode == "prewarmed" {
    let warming = ContinuousClock.now
    provider.prewarm()
    report.prewarmDispatchMilliseconds = elapsed(warming)
    try? await Task.sleep(for: .seconds(2))
  }
  for index in 0..<count {
    let state = thermal()
    guard state == "nominal" || state == "fair" else {
      report.samples.append(
        Sample(
          index: index, milliseconds: 0, status: "thermalStop",
          error: state, footprintBytes: footprint(), thermal: state))
      return
    }
    let begin = ContinuousClock.now
    do {
      let result = try await provider.generate(
        request: ModelRequest(
          messages: [ModelMessage(role: .user, content: "Reply with the single word: ready.")],
          purpose: .answer))
      let milliseconds = elapsed(begin)
      let status: String
      switch result {
      case .text(let text):
        status =
          ["ready", "ready.", "ready!"].contains(
            text.trimmingCharacters(in: .whitespacesAndNewlines).lowercased())
          ? "valid" : "textMismatch"
      case .refused: status = "refused"
      default: status = "unexpectedResponse"
      }
      report.samples.append(
        Sample(
          index: index, milliseconds: milliseconds, status: status,
          error: nil, footprintBytes: footprint(), thermal: thermal()))
      if index == 0 && status == "valid" {
        report.firstValidResponseFromConstructionMilliseconds = elapsed(start)
      }
      if status != "valid" { return }
    } catch {
      let status: String
      if case AgentError.modelUnavailable = error {
        status = "modelUnavailable"
      } else {
        status = "error"
      }
      report.samples.append(
        Sample(
          index: index, milliseconds: elapsed(begin), status: status,
          error: String(describing: error), footprintBytes: footprint(), thermal: thermal()))
      return
    }
  }
  withExtendedLifetime(provider) {}
}

@main struct ModelLifecycle {
  static func main() async throws {
    let arguments = Array(CommandLine.arguments.dropFirst())
    guard arguments.count == 2, ["control", "lazy", "prewarmed"].contains(arguments[0]),
      let count = Int(arguments[1]), (1...10).contains(count)
    else { throw AgentError.retrievalFailure("Expected mode and response count 1...10") }
    var report = Report(
      mode: arguments[0], prewarmWaitMilliseconds: arguments[0] == "prewarmed" ? 2000 : 0,
      openingFootprintBytes: footprint())
    if report.mode != "control" { await measureProvider(&report, count: count) }
    report.afterProviderScopeFootprintBytes = footprint()
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.sortedKeys]
    print(
      "LOCALAGENTKIT_MODEL_REPORT " + String(decoding: try encoder.encode(report), as: UTF8.self))
  }
}
