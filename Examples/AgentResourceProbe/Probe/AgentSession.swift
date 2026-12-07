import Foundation
import LocalAgentKitCore
import LocalAgentKitRuntime
import LocalAgentKitTools

actor CallCount {
  private(set) var count = 0
  func increment() { count += 1 }
}
struct CountingModel: LocalModelProvider {
  let base: any LocalModelProvider
  let calls: CallCount
  var requiresNetwork: Bool { base.requiresNetwork }
  var contextWindowTokens: Int? { base.contextWindowTokens }
  func tokenCount(for request: ModelRequest) async -> Int? { await base.tokenCount(for: request) }
  func generate(request: ModelRequest) async throws -> ModelResponse {
    await calls.increment()
    return try await base.generate(request: request)
  }
}
actor FixtureState: PermissionGate {
  private(set) var approvals = 0
  private(set) var saved = false
  func decide(for call: ToolCall, tool: ToolDescriptor) async -> PermissionDecision {
    guard call.name == "save_fixture_note", tool.name == call.name,
      tool.permission == .userConfirmation
    else { return .denied }
    approvals += 1
    return .approved
  }
  func save(_ text: String) throws {
    guard text.count > 20, text.lowercased().contains("blue watering can") else {
      throw ProbeFailure.incompleteSession
    }
    saved = true
  }
}
struct FixtureCalendar: AgentTool {
  let name = "read_fixture_calendar"
  let description = "Read the synthetic Community garden calendar fixture."
  let schema = ToolSchema.empty
  let permission = ToolPermission.readOnly
  let isParallelSafe = true
  let isCancellable = true
  func execute(arguments: ToolArguments) async throws -> ToolResult {
    try Task.checkCancellation()
    return ToolResult(
      callID: "", toolName: name,
      text: "Synthetic Community garden meeting: 2026-12-08 at 10:00 UTC, duration 30 minutes.")
  }
}
struct FixtureSave: AgentTool {
  let state: FixtureState
  let name = "save_fixture_note"
  let description = "Save the sample gardening checklist in temporary app memory."
  let schema = ToolSchema(
    parameters: ["body": ToolParameter(.string, description: "Checklist text")], required: ["body"])
  let permission = ToolPermission.userConfirmation
  let isParallelSafe = false
  let isCancellable = true
  func execute(arguments: ToolArguments) async throws -> ToolResult {
    try Task.checkCancellation()
    try await state.save(arguments.string("body") ?? "")
    return ToolResult(
      callID: "", toolName: name, text: "Sample gardening checklist saved in temporary app memory.")
  }
}
struct SessionPlanner: AgentPlanner {
  func selected(_ context: AgentContext) throws -> StateMachinePlanner {
    let steps: [WorkflowStep]
    switch context.goal {
    case "Read synthetic meeting":
      steps = [
        .tool("meeting", "Read fixture", "read_fixture_calendar", retries: 0),
        .respond(
          instruction: "State only the synthetic meeting name, date and time in one short sentence."
        ),
      ]
    case "Find synthetic notes":
      steps = [
        .tool(
          "notes", "Search fixture notes", "search_documents",
          ["query": .literal(.string("Community garden meeting"))], retries: 0),
        .respond(
          instruction:
            "Summarize the retrieved note in one short sentence, preserving blue watering can."),
      ]
    case "Create synthetic checklist":
      steps = [
        .respond(
          instruction:
            "Use prior conversation. Write four checklist items in under 30 words. Start with Prepare blue watering can. Include watering seedlings, checking soil and labeling pots."
        )
      ]
    case "Save synthetic checklist":
      steps = [
        .tool(
          "save", "Save fixture in RAM", "save_fixture_note",
          [
            "body": .model(
              hint:
                "Copy the four-item checklist from the previous answer. Preserve blue watering can. Return the checklist text only."
            )
          ], retries: 0),
        .respond(
          instruction: "Confirm that the gardening checklist was saved in one short sentence."),
      ]
    default: throw ProbeFailure.incompleteSession
    }
    return StateMachinePlanner(
      workflow: Workflow(
        name: "fixture", description: "Pinned synthetic resource workload", steps: steps),
      maxRepairs: 0)
  }
  func plan(context: inout AgentContext, tools: [ToolDescriptor], model: any LocalModelProvider)
    async throws -> AgentPlan
  {
    try await selected(context).plan(context: &context, tools: tools, model: model)
  }
  func next(context: inout AgentContext, tools: [ToolDescriptor], model: any LocalModelProvider)
    async throws -> PlannerDecision
  {
    try await selected(context).next(context: &context, tools: tools, model: model)
  }
  func observe(_ observation: ToolObservation, context: inout AgentContext) throws -> PlanRevision {
    try selected(context).observe(observation, context: &context)
  }
  func handleFailure(_ error: AgentError, context: inout AgentContext) throws -> PlanRevision {
    try selected(context).handleFailure(error, context: &context)
  }
}
struct AgentSession: Sendable {
  let model: any LocalModelProvider
  let search: DocumentSearchTool
  let thermal: (any ThermalStateSource)?
  func run() async throws -> SessionMetrics {
    let calls = CallCount()
    let state = FixtureState()
    let runtime = try AgentRuntime(
      configuration: AgentConfiguration(
        model: CountingModel(base: model, calls: calls),
        limits: ExecutionLimits(
          maxIterations: 4, maxToolCalls: 4, maxDuration: .seconds(45),
          maxModelCallDuration: .seconds(20))),
      tools: StaticToolSource([FixtureCalendar(), search, FixtureSave(state: state)]),
      planner: SessionPlanner(), gate: state, memory: ConversationMemory(),
      timeZone: TimeZone(secondsFromGMT: 0)!, thermalStateSource: thermal,
      now: { Date(timeIntervalSince1970: 1_796_637_600) })
    let events = await runtime.events()
    let observer = Task {
      for await event in events {
        if case .clarificationRequested = event { await runtime.cancelCurrentRun() }
      }
    }
    defer { observer.cancel() }
    func runTurn(_ goal: String) async throws -> AgentResponse {
      do { return try await runtime.run(goal) } catch {
        if Task.isCancelled || error is CancellationError { throw CancellationError() }
        throw SessionFailure.wrap(error, turn: goal)
      }
    }
    let meeting = try await runTurn("Read synthetic meeting")
    let notes = try await runTurn("Find synthetic notes")
    let checklist = try await runTurn("Create synthetic checklist")
    let saved = try await runTurn("Save synthetic checklist")
    return SessionMetrics(
      turns: 4,
      tools: meeting.toolCallCount + notes.toolCallCount + checklist.toolCallCount
        + saved.toolCallCount,
      modelCalls: await calls.count, approvals: await state.approvals,
      retrieved: notes.text.lowercased().contains("blue watering can"),
      checklist: checklist.text.lowercased().contains("blue watering can"),
      saved: await state.saved)
  }
}
