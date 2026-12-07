import Foundation
import LocalAgentKitCore

/// No model text or prompts are retained in failure diagnostics.
struct SessionFailure: Error, Sendable, CustomStringConvertible {
  let turn: String
  let category: String
  var description: String { "\(turn): \(category)" }
  static func wrap(_ error: any Error, turn: String) -> SessionFailure {
    let category: String
    switch error {
    case AgentError.guardrailRefusal: category = "guardrailRefusal"
    case AgentError.cancelled, is CancellationError: category = "cancelled"
    case AgentError.modelUnavailable: category = "modelUnavailable"
    case AgentError.contextLimitExceeded: category = "contextLimitExceeded"
    default: category = "executionFailure"
    }
    return SessionFailure(turn: turn, category: category)
  }
}
