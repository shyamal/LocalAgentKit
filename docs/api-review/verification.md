# M6-01 verification — 2026-12-07

## Evidence

- Fresh public symbol graphs: 1,174 retained source-authored declarations across seven
  library products, including zero in the reserved AppIntents placeholder. The five
  deliberately removed declarations are absent. The inventory includes extension
  members, protocol conformances/inheritance and availability metadata, with no absolute
  checkout paths. The review matrix accounts for all inventoried source files.
- Warning-free Swift build; full and offline suites: 909 registered functions passed.
- Three numeric regression functions cover whole/fractional/nonfinite/out-of-range
  conversion, large-number signature rendering and nested bound-value prompt rendering.
- Focused Thread Sanitizer: 35 permission/event/budget/numeric functions passed without
  reported races.
- Python checks: 86 passed, including six new inventory-generator tests.
- External package consumers FirstAgent and CustomTool compiled and ran with plain imports
  and their scripted models. Each made one synthetic tool call and returned the expected
  result (60 and 68 degrees Fahrenheit respectively).
- Generic iOS demo build succeeded with signing disabled. No physical-device acceptance
  or native model measurement was needed for access-level/numeric changes.
- Strict changed-file formatting, layering and whitespace checks passed.
- DocC build/static routes passed: six modules, 10,506 internal references. Public API
  documentation coverage checks passed during that build.
- Core: 99.80% (993/995); Runtime: 98.49% (2943/2988).
- Combined Core/Runtime coverage: 98.82% (3936/3983), unchanged from M5-09.

## Scope

The snapshot is a compiler/SDK-specific review record, not an API/ABI freeze or a promise
of cross-SDK equivalence. Read the migration and retention decisions in README.md before
using it as a future baseline. No native framework API was invented or changed. Policy,
error mapping, model reliability, privacy capture and an external security audit retain
separate roadmap tasks. M6-02 and M6-03 remain open.
