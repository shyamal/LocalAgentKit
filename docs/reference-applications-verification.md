# Reference applications (M6-11)

## Decision and scope

PRD §16 lists illustrative applications. Three existing flows implement scoped
personal-assistant, research-assistant and expense-assistant journeys in the
shared LocalAgentDemo iPhone/macOS host. M6-11 catalogs and verifies those flows;
it does not create three independent binaries or duplicate their controllers.
No SDK, application source, project, dependency, signing or public API changed.

The new Examples landing page and three walkthroughs provide setup, exact inputs,
expected observations, source/test maps, data ownership and approval boundaries.
The main README links them. The demo README's stale M3-10 pending-acceptance text
now agrees with the dated completed task and lifecycle evidence.

| Reference use case | Implemented scope | Existing physical evidence |
|---|---|---|
| Personal assistant | Canonical calendar → bundled notes → checklist → approved local note; bounded conversation checkpoints | `docs/guide-validation/iphone-demo-2026-11-03.md`; `docs/demo-conversation-resume.md` |
| Research assistant | User-selected PDF → isolated local retrieval → bounded answer with inspectable passages; replacement/close lifecycle | `docs/pdf-demo-verification.md`; `docs/pdf-lifecycle-2026-11-20.json` |
| Expense assistant | Scan/photo → native OCR → editable structured fields → approval → durable local row | `Examples/LocalAgentDemo/RECEIPT-VALIDATION.md`; `docs/receipt-photo-demo-verification.md` |

These are historical device observations, not new acceptance runs. The personal
flow does not include Contacts, and reminder registration does not demonstrate
reminder acceptance. Research uses NaturalLanguage embeddings rather than the
separately shipped opt-in MiniLM adapter; held-out calibration remains open.
Receipt acceptance does not establish OCR accuracy across other layouts.

## Current local checks — 2026-12-09

Based on main `94e8690` (M6-10 merged):

- `swift test --package-path Examples/LocalAgentDemo` succeeds: 45 registered
  functions in nine suites, including three opt-in native functions skipped.
  Scripted/mocked checks cover planner bounds, PDF ownership, receipt parsing,
  approval/persistence, conversation restore and voice cancellation wiring.
- Shared app builds succeed for macOS and generic iOS with signing disabled for
  the iOS build. Neither build installs or launches on a phone.
- Xcode reports AppIntents metadata extraction skipped on both platforms, plus
  the existing iOS orientation warning. No warning-free Xcode-build claim.
- All 154 Python automation tests pass.
- Strict demo-source format and whitespace checks pass; all local link targets
  in the four reference guides resolve to existing files/directories.

## Reproduce

From the repository root:

```bash
swift test --package-path Examples/LocalAgentDemo
xcodebuild -project Examples/LocalAgentDemo/LocalAgentDemo.xcodeproj \
  -scheme LocalAgentDemo -destination 'platform=macOS' \
  -derivedDataPath /tmp/lak-reference-macos CODE_SIGN_IDENTITY=- build
xcodebuild -project Examples/LocalAgentDemo/LocalAgentDemo.xcodeproj \
  -scheme LocalAgentDemo -destination 'generic/platform=iOS' \
  -derivedDataPath /tmp/lak-reference-ios CODE_SIGNING_ALLOWED=NO build
```

Follow `Examples/LocalAgentDemo/REFERENCE-USE-CASES.md` for manual UI checks.
No full SDK suite, coverage, API-freeze, native opt-in or new physical run was
performed for this catalog-only change. No independent developer validation,
whole-system offline/locality certification or release-readiness claim. M6-06,
M6-07 and M6-08 stay open. System file-provider and speech-asset downloads remain
host setup actions, not evidence of network-silent SDK execution.
