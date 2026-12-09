import FoundationModels
import LocalAgentKitCore
import LocalAgentKitProviders
import LocalAgentKitRuntime
import LocalAgentKitTesting

@main
struct FoundationModelsMigration {
  static func main() async throws {
    let prompt = "Explain why a checklist is useful in one sentence."
    if CommandLine.arguments.contains("--raw") {
      let session = LanguageModelSession(instructions: "Answer briefly in one sentence.")
      let response = try await session.respond(to: prompt)
      print(response.content)
      return
    }

    let model: any LocalModelProvider =
      CommandLine.arguments.contains("--device")
      ? FoundationModelProvider()
      : ScriptedModelProvider(responses: [.text("A checklist helps you remember important steps.")])
    let runtime = try AgentRuntime(
      configuration: AgentConfiguration(
        model: model,
        limits: ExecutionLimits(
          maxIterations: 2, maxToolCalls: 0, maxDuration: .seconds(45),
          maxModelCallDuration: .seconds(30)),
        networkPolicy: .never),
      tools: StaticToolSource([]),
      planner: StateMachinePlanner(
        workflow: Workflow(
          name: "single-answer", description: "Answer without tools",
          steps: [.respond(instruction: "Answer briefly in one sentence.")])),
      memory: ConversationMemory())
    do {
      let response = try await runtime.run(prompt)
      print(response.text)
      print("Tool calls: \(response.toolCallCount)")
    } catch AgentError.guardrailRefusal {
      print("The model declined. Offer a non-agentic path; do not retry the refusal.")
    }
  }
}
