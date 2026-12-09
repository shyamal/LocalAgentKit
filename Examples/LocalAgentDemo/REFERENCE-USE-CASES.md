# Three reference use cases

Use the committed LocalAgentDemo project on a supported Mac or physical iPhone.
See [build and run](README.md#build-and-run) before testing. These flows map to
PRD §16 and reuse existing implementations; they are not new agent capabilities.
Past physical acceptance is linked below. Record a fresh result when changing
OS/model versions rather than assuming the same answer will recur.

## Personal assistant

1. In Calendar, optionally create a synthetic **Budget review** meeting tomorrow
   at a known local time. Use a test calendar if you do not want to expose real
   meeting content to local generation. The app does not create the fixture meeting.
2. In the main chat, enter **What meetings do I have tomorrow?** Allow Calendar
   access if desired. Check the displayed date, timezone and actual event time.
   An empty calendar should finish normally; it cannot demonstrate a matching note.
3. Enter **Find my notes related to those meetings.** This searches bundled fixture
   notes, not Apple Notes or previously saved notes. Inspect the query and passages;
   a ranked result is not automatically a relevant match.
4. Enter **Create a preparation checklist.** Compare it to the earlier observations.
5. Enter **Save that as a note.** Inspect the approval request, then approve only
   the intended checklist. Check the actual saved-note result/checkmark.
6. For a denial check, ask to save another note and deny it. No new note should be
   written. Restart restores completed checkpointed turns, never a pending write.

Canonical wording selects bounded application workflows. Other wording uses the
open planner and can hit refusal, loop or step limits. The demo registers reminders
but this walkthrough does not validate reminder creation. Contacts are available
in the SDK and are not wired into this app. This is a scoped personal-assistant
example, not a complete personal information manager.

Read the [device acceptance protocol](DEVICE-VALIDATION.md),
[completed four-turn device evidence](../../docs/guide-validation/iphone-demo-2026-11-03.md), and
[conversation-resume evidence](../../docs/demo-conversation-resume.md).
The main chat checkpoints recent conversation separately from `notes.json` under
Application Support. Wait for saving to finish before terminating the app.

Source: [setup and bounded planner](LocalAgentDemo/AgentSetup.swift),
[chat and approval UI](LocalAgentDemo/ContentView.swift),
[planner tests](Tests/DemoPlannerTests.swift),
[resume tests](Tests/ConversationResumeTests.swift).

## Research assistant

1. Open **Ask a PDF**. Choose a downloaded English text-layer PDF whose answer you
   know. A small synthetic document is enough; private research content is optional.
2. Wait for indexing to complete. Ask a specific question containing useful search
   terms, such as **What is the proposed research method?** if that document has one.
3. Expand **Retrieved PDF passages**. Compare the answer with both those passages
   and the original PDF. Passage labels such as `[1]` are not page numbers.
4. Choose **Replace PDF**, select a different document, and verify the next answer
   uses only the replacement. Tap Done and reopen: previous PDF/chat should be gone.

Each question performs one search, then at most one tool-free answer request.
No evidence finishes without generation; fluent but unsupported answers remain
possible. No note-write tools are registered. Blank/image-only, protected,
invalid or oversized PDFs should show a failure rather than readiness.

PDF text, vectors and conversation are held in a separate ephemeral session;
closing/replacing clears its references and requests cancellation. Native work
already underway may retain memory until it returns. The source is not copied
into saved notes and PDF turns are not checkpointed. This is not a secure-erasure
or OS-cache guarantee. Selecting a cloud-backed file can trigger provider download.
NaturalLanguage embedding quality is limited; the opt-in Core AI/MiniLM adapter
is not integrated and held-out calibration remains pending.

Read [PDF lifecycle evidence](../../docs/pdf-lifecycle-2026-11-20.json) and
[original PDF verification](../../docs/pdf-demo-verification.md).
Source: [PDF session/planner/controller](LocalAgentDemo/AgentSetup.swift),
[PDF UI](LocalAgentDemo/ContentView.swift),
[portable tests](Tests/PDFSessionTests.swift),
[physical controller tests](DeviceTests/PDFLifecycleTests.swift).

## Expense assistant

1. Open **Receipt expense**, then choose the bundled sample. Confirm proposals
   include merchant **LOCAL DEMO CAFE**, date **2026-11-16**, total **1250.50 LKR**.
2. Correct any missing or inaccurate fields before saving. OCR proposals are not
   authoritative. For a real receipt on iPhone, use **Scan receipt**, crop a single
   clear page, and inspect Recognized text if date/total are missing.
3. Tap **Review and save expense**. Inspect the immutable fields in the approval
   request, approve, and confirm the saved row/checkmark.
4. Close and reopen **Receipt expense**. The saved structured row should remain.
   Try a separate denied save: it must not append a row.

This flow uses native OCR and deterministic field parsing, with no generative
model. It persists approved structured records in `expenses.json`, separately
from notes and conversation. Photos and raw OCR are not saved by the flow.
The host's own photo library/source file is unaffected. Reapproving the same
record identity is idempotent; separately importing a duplicate receipt creates
a different record and is not semantic duplicate detection.

Read [receipt permissions, storage and physical acceptance](RECEIPT-VALIDATION.md).
Source: [receipt UI](LocalAgentDemo/ReceiptView.swift),
[session/store and approval](LocalAgentDemo/ReceiptSession.swift),
[conservative parser](LocalAgentDemo/ReceiptTextParser.swift),
[receipt tests](Tests/ReceiptSessionTests.swift).

## Validation boundaries

The automated demo suite uses scripted models/test doubles except for explicitly
opted-in native tests. A registered native test that skips by default is not new
native acceptance. The existing dated device records document previous user
observations; M6-11 does not claim a new iPhone session. Builds and portable tests
verify composition and bounded behavior, not every PRD feature or open-ended
model accuracy. Independent security audit, network capture/delegation and full
document-locality verification remain open.
