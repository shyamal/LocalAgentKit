import CryptoKit
import Foundation
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitTools
import SwiftUI
import UIKit

@main struct AgentResourceProbeApp: App {
  @Environment(\.scenePhase) private var scenePhase
  @State private var operation: Task<Void, Never>?
  @State private var autoran = false
  @State private var status =
    "Synthetic meeting and notes only. Saves stay in RAM. No personal data access."
  var body: some Scene {
    WindowGroup {
      VStack(spacing: 20) {
        Text("Full agent resource probe").font(.title)
        Text(status).textSelection(.enabled)
        if operation != nil { ProgressView() }
        Button("Run wired smoke") { start(seconds: 15) }.disabled(operation != nil)
        Button("Run sustained smoke (4 minutes)") { start(seconds: 60) }.disabled(operation != nil)
        Button("Run full agent battery protocol (20 minutes)") { start(seconds: 300) }.disabled(
          operation != nil)
        Text(
          "For battery measurement, unplug first, keep brightness unchanged and leave this screen open. Four phases may overrun to finish a bounded session. Critical thermal pressure stops the run."
        ).font(.footnote)
        Button("Cancel") { operation?.cancel() }.disabled(operation == nil)
      }.padding()
        .task { autorun() }
        .onChange(of: scenePhase) { _, value in
          if value != .active { operation?.cancel() } else { autorun() }
        }
    }
  }
  @MainActor private func autorun() {
    guard scenePhase == .active, !autoran,
      ProcessInfo.processInfo.environment["AGENT_RESOURCE_SMOKE"] == "1"
    else { return }
    autoran = true
    let runID =
      ProcessInfo.processInfo.environment["AGENT_RESOURCE_RUN_ID"].flatMap(UUID.init(uuidString:))
      ?? UUID()
    let seconds =
      ProcessInfo.processInfo.environment["AGENT_RESOURCE_SMOKE_SECONDS"] == "60" ? 60 : 15
    start(seconds: seconds, runID: runID)
  }
  @MainActor private func start(seconds: Int, runID: UUID = UUID()) {
    guard operation == nil else { return }
    operation = Task {
      let device = UIDevice.current
      let previousMonitoring = device.isBatteryMonitoringEnabled
      let previousIdle = UIApplication.shared.isIdleTimerDisabled
      device.isBatteryMonitoringEnabled = true
      UIApplication.shared.isIdleTimerDisabled = true
      defer {
        device.isBatteryMonitoringEnabled = previousMonitoring
        UIApplication.shared.isIdleTimerDisabled = previousIdle
        operation = nil
      }
      var log: ResourceLog?
      var reportName: String?
      do {
        if seconds == 300 {
          let snapshot = DeviceSampling.take()
          guard snapshot.batteryState == "unplugged", snapshot.batteryLevel != nil else {
            status = "Unplug the iPhone before starting the battery protocol."
            return
          }
        }
        status = "Preparing synthetic retrieval outside measurement…"
        let data = try Data(
          contentsOf: Bundle.main.url(forResource: "workload", withExtension: "json")!)
        let fixture = try JSONDecoder().decode(Fixture.self, from: data)
        let embedding = NLEmbeddingProvider()
        let store = InMemoryVectorStore()
        try await RetrievalPipeline(embeddingProvider: embedding, vectorStore: store)
          .ingest(DocumentLoader.load(text: fixture.notes, title: "Synthetic Project Atlas"))
        let session = AgentSession(
          model: FoundationModelProvider(),
          search: DocumentSearchTool(
            embeddingProvider: embedding, vectorStore: store, limit: 1),
          thermal: ProcessInfoThermalStateSource())
        let directory = try FileManager.default.url(
          for: .documentDirectory, in: .userDomainMask,
          appropriateFor: nil, create: true
        ).appendingPathComponent("agent-resource-\(runID.uuidString)")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        reportName = directory.lastPathComponent
        let sink = try ResourceLog(
          url: directory.appendingPathComponent("events.jsonl"), runID: runID)
        log = sink
        #if DEBUG
          let configuration = "Debug"
        #else
          let configuration = "Release"
        #endif
        try await sink.write(
          "started",
          metadata: [
            "configuration": configuration, "secondsPerPhase": String(seconds),
            "intervalSeconds": "1",
            "workloadSHA256": SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(),
            "os": device.systemVersion, "deviceModel": "iPhone",
            "startedAt": ISO8601DateFormatter().string(from: Date()),
            "permission": "fixture-only automatic approval; RAM save; no human latency",
          ])
        status = "Running \(seconds)-second phases: idle, agent1, agent2, agent3."
        try await ResourceProbe().run(
          seconds: Double(seconds), log: sink,
          sample: { await DeviceSampling.take() }, operation: { try await session.run() })
        try await sink.close()
        log = nil
        status = "Finished. Report: \(directory.lastPathComponent)"
      } catch {
        try? await log?.close()
        status =
          "Incomplete: \(error). No battery conclusion. Report: \(reportName ?? "not started")"
      }
    }
  }
}
private struct Fixture: Decodable { let notes: String }
