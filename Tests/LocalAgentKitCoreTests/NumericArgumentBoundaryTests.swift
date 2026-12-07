import LocalAgentKitCore
import Testing

@Suite struct NumericArgumentBoundaryTests {
  @Test func intConversionAcceptsOnlyRepresentableWholeValues() {
    #expect(ToolArguments(["x": .double(3)]).int("x") == 3)
    #expect(ToolArguments(["x": .int(Int.max)]).int("x") == Int.max)
    #expect(ToolArguments(["x": .double(Double(Int.min))]).int("x") == Int.min)
    for value in [
      1.5, Double(Int.max), Double.greatestFiniteMagnitude,
      -Double.greatestFiniteMagnitude, Double.infinity, -Double.infinity, Double.nan,
    ] {
      #expect(ToolArguments(["x": .double(value)]).int("x") == nil)
    }
  }

  @Test func signatureHandlesLargeNumbersWithoutChangingOrdinaryIntegerEquivalence() {
    #expect(ToolArguments(["x": 3]).signature == ToolArguments(["x": .double(3)]).signature)
    for value in [
      Double(Int.max), Double.greatestFiniteMagnitude,
      -Double.greatestFiniteMagnitude, Double.infinity, Double.nan,
    ] {
      let signature = ToolArguments(["x": .double(value)]).signature
      #expect(signature.contains(String(value)))
    }
  }
}
