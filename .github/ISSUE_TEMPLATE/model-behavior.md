---
name: Model refusal or context-limit behavior
about: Report a guardrail refusal or context-window failure with a small redacted reproduction
---

## Observed behavior

Exact typed error or visible symptom (guardrail refusal, context limit, or uncertain):
Expected outcome:

## Environment

SDK revision, OS/build, Xcode, hardware class:
Provider and planner (scripted/mock/native/custom), local model readiness:
Relevant context/iteration/tool limits and approximate input sizes:

## Minimal reproduction

Use synthetic content where possible. Include a small code snippet and whether
it reproduces on a new conversation. Do not post personal documents, full private
prompts, raw calendar/receipt/audio data, credentials or model transcripts.

## Outcome and related reports

Frequency among attempts (if known; distinguish from a measured success rate):
Related issue/discussion or suspected duplicate:
Workaround tried and actual result:

A refusal is terminal; do not repeatedly retry it to collect a passing sample.
A context failure is different from iteration/tool limits or model unavailability.
Maintainers classify reports after review; issue volume does not establish a
runtime failure rate or causal OS regression. See the M14 tracking policy in
`docs/issue-signal-tracking.md`.
