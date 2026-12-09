# Onboarding timing instrumentation (M6-14)

## Implemented boundary

PRD M12 tracks clone/package add to first successful runtime call in a fresh
project through onboarding feedback or opt-in telemetry. This implementation
chooses **explicit local feedback**, without SDK changes, automatic collection,
network calls, participant identity or an uploader.

`Scripts/onboarding_timer.py` runs one foreground timing process. The participant
starts it immediately before setup, then declares a successful returned runtime
run or an incomplete attempt. It records unrounded wall/monotonic intervals and
reported mode, entry, fresh-project status, familiarity, cache state and revision.
Interrupted attempts remain visible. A reported success is eligible only for a
reported fresh project with consistent clocks, and always retains the
participant-reported/unverified label. Observer delay is included. No time-target
pass or independently verified success is emitted.

A fresh local output file is reserved before timing, with no overwrite. An
interruption before start or process crash can leave no completed report; this
is explicitly documented as missing evidence, never a zero-time success. Clock
backwards/discrepancy handling fails eligibility closed. The five-second tolerance
and undetected smaller changes are disclosed. There is no reboot-resume path.

The guide explains bootstrap disclosure, setup/build/assistance inclusion,
scripted/native separation, existing-project follow-ups, voluntary sharing and
privacy boundaries. The independent-developer procedure links it while retaining
its own evidence and deferred validation gates.

## Local verification — 2026-12-09

Based on main `94c98c1` (M6-13 merged):

- Seven new Python tests cover raw interval/mode retention, incomplete/interrupted
  and existing-project ineligibility, clock jumps/backwards/invalid samples,
  invalid outcomes, retry time, fresh-file/no-overwrite behavior, Ctrl-C retention
  and CLI metadata rejection before file creation.
- All 161 Python automation tests pass.
- End-to-end CLI smoke writes existing-project maintainer feedback with a simulated
  success input; it correctly exits 1 and remains ineligible. A second invocation
  refuses to overwrite it (exit 2), preserving bytes. This is an automated timer
  test, not a real first successful runtime or adoption sample.
- All 37 local link targets in the four affected guides exist; whitespace checks pass.

```bash
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
python3 Scripts/onboarding_timer.py --help
```

No SDK/API/manifest/dependency changes, native inference, actual onboarding
participant, population baseline or independent developer validation was performed.
No user report is committed. The under-30-minute M1 target and M12 adoption
measurement remain unverified by people; this task supplies the opt-in instrument.
No full Swift suite, coverage, API freeze, DocC conversion, device or Thread
Sanitizer rerun is claimed for this stdlib-Python/documentation change. Existing
CI discovers the new Python tests. Security/network/locality gates remain open.
