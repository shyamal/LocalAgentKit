import Testing

@testable import ModelLifecycle

@Suite struct DurationTests {
  @Test func subsecondUnitsConvertToMilliseconds() {
    #expect(milliseconds(.milliseconds(250)) == 250)
    #expect(abs(milliseconds(.microseconds(123)) - 0.123) < 1e-9)
    #expect(abs(milliseconds(.nanoseconds(1)) - 0.000001) < 1e-12)
  }
  @Test func wholeAndFractionalSecondsRemainTogether() {
    #expect(milliseconds(.seconds(2) + .milliseconds(300)) == 2300)
    #expect(milliseconds(.zero) == 0)
  }
}
