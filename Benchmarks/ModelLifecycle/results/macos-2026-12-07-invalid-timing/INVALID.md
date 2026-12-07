# Invalid timing run — excluded from performance conclusions

The new benchmark divided Duration attoseconds by 1e6 instead of 1e15 when converting
to milliseconds. All timing fields and summaries from this run are invalid. Positive-only
validation initially missed the scale error. Raw observations/provenance are retained
unchanged; do not repair or pool these timings into a comparison. The corrected source,
unit regression checks and timeout-range validation precede the replacement run.
Memory/status observations are also excluded from the accepted protocol results rather
than selectively reusing portions of an invalid run. No cold-system-model claim is made.
