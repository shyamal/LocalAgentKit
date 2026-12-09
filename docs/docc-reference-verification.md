# Complete DocC reference (M6-10)

## Scope

Based on main `ade4455` (M6-09 merged), the six implemented library catalogs now
explicitly curate every source-authored public top-level entry in the fresh macOS
symbol graphs. Added 54 previously missing entries to grouped module Topics and
a reference-scope guide. Member/nested reference pages remain under their parents.
No SDK source, manifest, dependency, public API or frozen baseline changed.

The existing comment gate now also checks top-level navigation as part of
`Scripts/build-docs.py`, already invoked by the documentation workflow. Curation
requires an explicit symbol bullet under Topics, not a name mentioned in prose.
Missing catalogs/graphs, mismatched graph identities and an empty authored module
fail closed. Extension graphs are included; imported/generated entries and nested
members do not require root links. Strict DocC conversion validates the links.

## Local verification — 2026-12-09

| Module | Authored public declarations with comments | Curated top-level entries |
|---|---:|---:|
| Core | 567/567 | 79/79 |
| Runtime | 236/236 | 39/39 |
| Providers | 119/119 | 14/14 |
| Tools | 109/109 | 15/15 |
| SwiftUI | 54/54 | 3/3 |
| Testing | 89/89 | 13/13 |
| Total | 1,174/1,174 | 163/163 |

- Fresh public symbol extraction and six DocC conversions pass with warnings as errors.
- Merged static archive passes all six module routes and 10,818 internal topic references.
- All 154 Python tests pass, including four added curation regressions.
- FirstAgent and CustomTool scripted executables run; CustomTool's four tests pass.
- Strict guide-source format, documentation workflow lint and diff whitespace checks pass.

Reproduce the reference checks:

```bash
python3 Scripts/build-docs.py --output /tmp/localagentkit-reference-new.doccarchive
python3 Scripts/check-docs.py /tmp/localagentkit-reference-new.doccarchive
python3 -m unittest discover -s Scripts/tests -p 'test_*.py'
```

## Limits

This closes the authored reference/navigation task, not an independent accuracy
review of every comment. A macOS symbol graph is toolchain/platform-specific;
iOS API shape remains separately protected by frozen baselines. Empty AppIntents,
imported/synthesized API and standalone evaluation/benchmark apps are excluded.
No live deployment, browser rendering or independent newcomer validation was run.
No native/device, full SDK suite, coverage or API-freeze rerun is claimed for this
documentation/tooling-only change. M6-06/07/08 and deferred independent guide
validation remain open; this is not a release or privacy/security certification.
