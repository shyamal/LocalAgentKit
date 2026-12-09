# Opt-in onboarding timing (M6-14 / M12)

M12 is the time from clone/package add to the first successful runtime call in a
fresh project. `Scripts/onboarding_timer.py` records local onboarding feedback;
it is not SDK telemetry. It sends nothing, launches no setup commands, captures
no terminal output, and never changes an application's model or permissions.
Participation and any later sharing are separate, voluntary actions.

This instruments the metric. It does not establish an adoption baseline or close
the deferred independent-developer validation. No independent participant result
has been collected by this task.

## Before starting

Use Python 3 in a separate terminal. Check platform/toolchain prerequisites first,
and record installation/model-asset preparation separately in the
[independent validation form](developer-validation.md). Once timing starts, count
builds, dependency downloads, errors, assistance and retries. Do not pause it.

Obtain the helper before the measured clone/package add, for example from an
existing checkout:

```bash
cp Scripts/onboarding_timer.py /tmp/lak-onboarding-timer.py
```

This bootstrap is outside the recorded window; disclose it. Use a new destination
project for a fresh sample. Declare warm/cold/unknown build caches honestly: a
new project does not prove cold dependencies or model assets. Use a reviewed SDK
commit as the revision argument rather than personal details or source paths.

## Record a session

In the timer terminal:

```bash
python3 /tmp/lak-onboarding-timer.py \
  --output /tmp/lak-onboarding-new.json \
  --mode scripted --entry clone --project fresh \
  --familiarity unfamiliar --cache unknown \
  --sdk-revision <reviewed-commit>
```

Replace the revision placeholder and choose metadata matching the actual session.
Use `--entry package-add` when adding the package to a new consumer project.
Familiarity is `maintainer`, `familiar` or `unfamiliar`; none is machine-attested.
The output path must be new and its parent must exist. Existing files are never
overwritten; choose a new filename for each attempt.

Press Return immediately before beginning clone/package add in your work terminal.
Follow [the first-agent guide](../Documentation/LocalAgentKitRuntime.docc/BuildYourFirstAgent.md).
Type `success` in the timer terminal only after `AgentRuntime.run` actually
returns successfully. A build, displayed model fragment, final-looking sentence,
refusal or loop/deadline failure is not success. The first-agent protocol additionally
requires its actual calculator result; note that in the validation form.

Type `incomplete` if the participant stops without a successful run. Ctrl-C or
input EOF while the timer is running records `interrupted`; do not discard these
attempts when reporting success rates. Pressing Ctrl-C before starting writes no
completed report. Force-kill, crash or power loss may leave an empty/partial file;
that is missing evidence, never a zero-second success.

## Scripted and native paths are separate

Use `--mode scripted` for the guide's deterministic path, `--mode native` for
real local inference. The flag describes your observation; the helper does not
inspect the process or verify which provider ran. Do not pool their times.

If you attempt native generation after a scripted run in the same project, use
`--project existing`; that follow-up is useful feedback but ineligible as a fresh
M12 sample. A native fresh-project sample needs its own clone/package-add start
and honest cache/asset declarations. A native refusal or unavailable model remains
incomplete, even if scripted setup worked. Do not retry a refusal merely to get a
passing timing record.

## Interpret the local JSON

Schema version 1 records an opaque session UUID, UTC start/end, unrounded wall
and monotonic seconds, outcome, reported metadata and explicit limitations. No
participant name, transcript, prompt, calendar, path, OS identifier, boot token
or automatic hardware fingerprint is stored. The printed local output path is
for your own convenience; the JSON contains no output path.

`eligibleReportedM12Sample` is true only for participant-reported success in a
reported fresh project with consistent clocks. It is **not independently verified
success**. The observer delay between the returned run and typing success remains
in the interval; this is a conservative observed setup window, not an instrumented
exact runtime timestamp. Wall time includes waits; discrepancies over five seconds
between wall/monotonic time (or either clock moving backwards) make the attempt
ineligible. Smaller clock changes are not detected. Never round a borderline time
down or treat eligibility as passing the separate under-30-minute M1 target.

Exit 0 means an eligible reported sample, exit 1 means an incomplete/interrupted,
existing-project or clock-inconsistent record, and exit 2 means setup/report error.
Report errors may leave a partial reserved file; parse and inspect before use.
A single process owns the timing window, so rebooted sessions cannot silently resume.

Keep raw reports private by default. Review metadata before voluntarily sharing
an individual report or aggregate. No uploader, analytics service, automatic event
hook, persistent participant identity or background collection is included. Delete
your local files when no longer needed. The helper does not manage backups.

## Review evidence before claiming a metric

Retain all attempted outcomes and state the fresh-project, familiarity, provider
mode and cache mix. Review supporting runtime/tool output locally with participant
consent, record any assistance and use independent sessions for the deferred guide
gates. This helper cannot certify a genuine runtime return, unfamiliarity, app
correctness, native quality or a population-wide adoption time. No M12 baseline
or M1/M2 independent validation is inferred from automated timer tests.
