# Foundation Models migration comparison

This command-line example compiles the direct `LanguageModelSession` path beside
an SDK `AgentRuntime` path with one preselected answer workflow. No tools, files,
permissions or native generation are used in the default scripted mode.

From the repository root:

```bash
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration
```

Expected output:

```text
A checklist helps you remember important steps.
Tool calls: 0
```

The answer is a fixed script, not a model-reasoning result. Core, Runtime and
Providers are consumer imports; Testing supplies that script. Requires full
Xcode 27, Swift 6.2+ and macOS 26.4+ even for the scripted build.

## Optional native comparison

On a supported Apple Intelligence Mac with local assets ready:

```bash
# SDK budgeting, limits, completed-turn memory and refusal mapping:
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration --device
# Direct framework call; --raw takes precedence over --device:
swift run --package-path Examples/FoundationModelsMigration FoundationModelsMigration --raw
```

Both native branches run on this Mac, not a connected iPhone. No native path is
run in CI. They express the same application intent, but runtime instructions,
transcript handling and output can differ. No latency/parity benchmark is implied.
The raw branch throws framework errors; the SDK branch handles terminal refusal
with a non-agentic fallback message and lets other errors propagate. Neither
branch retries a refusal. The SDK runtime's memory is only in RAM and this process
exits after one request; no checkpoint or raw transcript conversion is performed.

See [migration guide](../../Documentation/LocalAgentKitRuntime.docc/MigratingFromFoundationModels.md)
for tools, approval, completed-turn import, streaming, cancellation and host-owned
storage/network boundaries. See [source](Sources/FoundationModelsMigration/FoundationModelsMigration.swift)
for the full compiled setup. No SDK/application data migration is performed by
this example.
