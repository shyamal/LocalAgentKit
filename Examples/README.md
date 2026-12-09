# Reference applications

Start with [LocalAgentDemo](LocalAgentDemo/README.md), the shared iPhone/macOS app
for three PRD §16 use cases. These are three isolated flows in one application,
not three separately packaged apps. The calendar/chat flow, PDF session and receipt
session deliberately have different data ownership and approval behavior.

| PRD §16 use case | Open in the app | Building blocks | Evidence and limits |
|---|---|---|---|
| Personal assistant | Main chat | Calendar, reminders, bundled-note RAG, saved local notes, conversation checkpoints, confirmation | [Four-turn walkthrough](LocalAgentDemo/REFERENCE-USE-CASES.md#personal-assistant); device acceptance includes the canonical calendar/notes/checklist/save sequence, not every open-ended tool combination. Contacts are an SDK tool, not registered in this demo. |
| Research assistant | Ask a PDF | Native PDF extraction, isolated retrieval, local generation, source excerpts | [PDF walkthrough](LocalAgentDemo/REFERENCE-USE-CASES.md#research-assistant); prior user-PDF and replacement/reopen acceptance, with uncalibrated retrieval and experimental answers. |
| Expense assistant | Receipt expense | Native OCR, editable fields, confirmed structured write, local JSON store | [Receipt walkthrough](LocalAgentDemo/REFERENCE-USE-CASES.md#expense-assistant); prior scanned-receipt/save/reopen acceptance, without general OCR-accuracy certification. |

The app also offers [Voice question](LocalAgentDemo/VOICE-VALIDATION.md) on iPhone.
It demonstrates speech input/output, not a complete field-service or industrial
assistant. Study/flashcard, enterprise knowledge and developer-code-analysis apps
are not implemented reference flows here.

## Run the reference host

From the repository root, open the committed project:

```bash
open Examples/LocalAgentDemo/LocalAgentDemo.xcodeproj
```

Select `LocalAgentDemo`, choose a supported Mac or physical iPhone, and run.
For iPhone signing, select your development team locally; no team ID is committed.
See [build commands and requirements](LocalAgentDemo/README.md#build-and-run).
Real generative flows require supported Apple Intelligence hardware and local model
readiness; iOS Simulator cannot run the system generative model. Receipt extraction
uses Vision and does not call a generative model. Camera scanning requires iPhone.

Start with the [step-by-step scenarios](LocalAgentDemo/REFERENCE-USE-CASES.md).
Do not infer successful authorization, answer accuracy or privacy guarantees from
a successful build. System speech assets and cloud file providers can download
content outside an SDK agent run; setup and file selection are host-owned actions.

## Smaller learning examples

- [FirstAgent](FirstAgent): calculator with scripted output by default and opt-in
  real-model generation; begin here to learn the runtime with no device data.
- [CustomTool](CustomTool): temperature conversion, argument validation and tests;
  begin here to implement an application-owned tool.

- [FoundationModelsMigration](FoundationModelsMigration): direct platform calls
  beside a bounded SDK answer workflow; scripted by default, native paths opt-in.

## Measurement utilities

EmbeddingProbe, MultimodalProbe, PlanningProbe and AgentResourceProbe are developer
measurement hosts, not additional end-user reference applications. Their synthetic
fixtures and retained reports have their own protocols and validity limits.
