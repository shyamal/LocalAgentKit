# Full agent resource probe (M6-05)

Isolated developer app; it never replaces the demo or reads Calendar, Notes, photos,
microphone audio or documents. The real on-device model runs four bounded agent turns:
a synthetic meeting, real document search over one synthetic note, a checklist using
conversation memory, then a permission-gated save in volatile RAM. A private gate approves
only the private fixture save automatically. This measures the permission execution path,
not human decision time or permission UI. No SDK defaults or public APIs change.

Version 2 uses an ordinary community-garden meeting and gardening notes/checklist.
The declared state-machine workflows are pinned workload control, not an evaluation of
open planning or evidence reversing the M5-03 planning decision. Native asset preparation
and note ingestion occur before timing. Missing assets, refusals, empty retrieval, invalid
save content or failed turns abort the run rather than becoming fast successes.

## Run

Open the committed Xcode project, select a physical iPhone with Apple Intelligence available,
and build **Release** using your local signing team. Simulator cannot run this workload.
Generate project edits with `xcodegen generate --spec Examples/AgentResourceProbe/project.yml`.

```bash
xcodebuild -project Examples/AgentResourceProbe/AgentResourceProbe.xcodeproj \
  -scheme AgentResourceProbe -configuration Release -destination 'generic/platform=iOS' \
  -derivedDataPath /tmp/lak-agent-resources DEVELOPMENT_TEAM=<team-id> \
  -allowProvisioningUpdates build
xcrun devicectl device install app --device <device-id> \
  /tmp/lak-agent-resources/Build/Products/Release-iphoneos/AgentResourceProbe.app
```

First use **Run wired smoke** (15 seconds per phase, always ineligible for battery conclusions).
**Run sustained smoke (4 minutes)** uses 60-second phases for a longer diagnostic before the
full protocol; it is also battery-ineligible. Set `AGENT_RESOURCE_SMOKE_SECONDS` to `60`
with the autorun environment below to select it. No environment variable autoruns the
20-minute battery protocol.
An explicit development launch can autorun this short check:

```bash
xcrun devicectl device process launch --device <device-id> --terminate-existing \
  --environment-variables '{"AGENT_RESOURCE_SMOKE":"1","AGENT_RESOURCE_RUN_ID":"<fresh-uuid>"}' \
  dev.localagentkit.agentresourceprobe
```

Then unplug, hold brightness unchanged, and tap **Run full agent battery protocol (20 minutes)**.
Leave the probe visible through all four phases. There are 300 seconds idle followed by
three 300-second full-agent phases. Active phases finish the current bounded session, so
actual duration can exceed 20 minutes. Sessions pause one second apart. Sampling runs every
second concurrently with model/tool work. Backgrounding cancels; critical or unknown thermal
state stops admission. Native framework cancellation may finish asynchronously; no claim of
instant OS-service shutdown is made. The idle timer and battery monitoring settings are restored.

Only after **Finished**, reconnect and retrieve the exact newly reported synthetic folder:

```bash
xcrun devicectl device copy from --device <device-id> \
  --domain-type appDataContainer --domain-identifier dev.localagentkit.agentresourceprobe \
  --source Documents/agent-resource-<UPPERCASE-UUID> --destination /tmp/agent-resource-<UUID>
python3 Benchmarks/AgentResources/inspect.py Benchmarks/AgentResources/workload.json \
  /tmp/agent-resource-<UUID>/events.jsonl /tmp/agent-resource-summary.json \
  --expected-run-id <UUID>
```

Never export an entire app container. Manual starts always use a new UUID. The development run-ID environment variable applies
only to the smoke autorun; repeated IDs fail rather than overwrite evidence.
The app writes only content-free JSONL metrics, snapshots and run metadata. Checklist text
and model transcripts are not retained. Keep raw logs with their summary and a manifest of
source revision, dirty source hashes, workload hash, executable hash, device model/OS and toolchain.
No device identifier, signing team or provisioning material belongs in retained evidence.

## Interpretation and checks

The inspector requires a finished Release run, all four phases at least 300 seconds,
successful sessions, no gaps over five seconds, foreground activity, known noncritical thermal
states, known unplugged battery readings, no increasing battery level, stable low-power mode
and brightness within 0.01. Otherwise **no battery drop is reported**, even for completed runs.
A zero observed percentage change is not zero energy. Caller footprint excludes OS-hosted model
services; idle is context, not a causal subtraction. No joule, hourly drain, true cold-load or
unload claims can be made from this protocol. One run is descriptive, not device certification.

```bash
swift test --package-path Examples/AgentResourceProbe
python3 -m unittest discover -s Scripts/tests -p test_agent_resources.py
xcrun swift-format lint --configuration .swift-format --strict --recursive \
  Examples/AgentResourceProbe/Probe Examples/AgentResourceProbe/App \
  Examples/AgentResourceProbe/Tests Examples/AgentResourceProbe/Package.swift
```

Portable tests use scripted generation and fixture embeddings. They exercise the real runtime,
RAG and permission gate, but do not establish native resource behavior. The full physical
protocol has now passed inspection; see [the recorded results](../../Benchmarks/AgentResources/README.md)
for measurements, retained evidence and their limits.

## Refusals and failed reports

A model guardrail refusal still stops the entire protocol immediately. It is never
retried or counted as a completed session, and it never produces a battery conclusion.
The terminal JSONL record contains only `failedTurn` and `failureCategory` (no prompt,
answer or platform refusal text), and the failure UI includes the exact report folder.
A completed short diagnostic does not guarantee a long run will avoid refusals.

Version 1's byte-exact fixture is retained as `Benchmarks/AgentResources/workload-v1.json`.
Use that file when reinspecting the historical v1 smoke reports. The failed long run
also retains its original fixture beside its raw log. Do not pool v1 and v2 performance
observations: wording changed, and native model service state is uncontrolled.
