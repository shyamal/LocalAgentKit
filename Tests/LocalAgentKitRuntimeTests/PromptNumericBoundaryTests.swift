import LocalAgentKitCore
import Testing

@testable import LocalAgentKitRuntime

@Suite struct PromptNumericBoundaryTests {
  @Test func largeBoundValuesRenderWithoutIntegerOverflow() {
    let value = Double.greatestFiniteMagnitude
    #expect(PromptText.render(.double(value)) == String(value))
    #expect(PromptText.render(.array([.double(value)])) == "[" + String(value) + "]")
    #expect(PromptText.render(.double(3)) == "3")
  }
}
