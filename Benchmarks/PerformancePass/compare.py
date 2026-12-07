"""Replay retained raw benchmark reports before reporting a scoped host performance review."""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RETRIEVAL = load_module('retrieval_scale_comparison', ROOT / 'Benchmarks/RetrievalScale/run.py')
LIFECYCLE = load_module('lifecycle_comparison', ROOT / 'Benchmarks/ModelLifecycle/run.py')


def retrieval(directory):
    manifest = json.loads((directory / 'manifest.json').read_text())
    raw = json.loads((directory / 'runs.json').read_text())
    workload = manifest['workload']
    expected = {(s, c, d) for s in workload['stores'] for c in workload['counts']
                for d in workload['dimensions']}
    preparations = raw['preparations']
    expected_preparations = {(c, d) for c in workload['counts'] for d in workload['dimensions']}
    if (len(preparations) != len(expected_preparations) or
            {(r['count'], r['dimensions']) for r in preparations} != expected_preparations):
        raise ValueError('Missing or duplicate preparation process')
    for row in preparations:
        if row['store'] != 'file':
            raise ValueError('Unexpected preparation store')
        RETRIEVAL.validate_report(row, workload, row, 'prepare')
        if row.get('maximumResidentBytes', 0) <= 0 or row.get('peakFootprintBytes', 0) <= 0:
            raise ValueError('Invalid preparation memory')
    for row in raw['runs']:
        if (row['store'], row['count'], row['dimensions']) not in expected:
            raise ValueError('Unexpected retrieval case')
        RETRIEVAL.validate_report(row, workload, row, 'query')
        for field in ('maximumResidentBytes', 'peakFootprintBytes'):
            if type(row.get(field)) is not int or row[field] <= 0:
                raise ValueError('Invalid process memory')
    summary = RETRIEVAL.summarize(raw['runs'], workload)
    if summary != json.loads((directory / 'summary.json').read_text()):
        raise ValueError('Saved retrieval summary does not match raw samples')
    return manifest, summary


def compare(baseline, current, lifecycle):
    before_manifest, before = retrieval(baseline)
    current_manifest, after = retrieval(current)
    if (before_manifest['workloadSHA256'] != current_manifest['workloadSHA256'] or
            before_manifest['workload'] != current_manifest['workload']):
        raise ValueError('Retrieval workloads are not comparable')
    target = current_manifest['workload']['hostAssessment']
    cells = []
    for row in after:
        old = next(v for v in before if (v['store'], v['count'], v['dimensions']) ==
                   (row['store'], row['count'], row['dimensions']))
        applies = row['count'] == target['count']
        budget = row['queryP95Milliseconds'] <= target['warmQueryP95Milliseconds']
        budget = budget and row['maximumResidentBytes'] <= target['peakResidentBytes']
        if row['store'] == 'file':
            budget = budget and row['maximumLoadMilliseconds'] <= target['fileLoadMilliseconds']
            budget = budget and row['fitsDefaultFileBudget']
        cells.append(dict(store=row['store'], count=row['count'], dimensions=row['dimensions'],
                          baselineQueryP95Milliseconds=old['queryP95Milliseconds'],
                          currentQueryP95Milliseconds=row['queryP95Milliseconds'],
                          baselineMaximumResidentBytes=old['maximumResidentBytes'],
                          currentMaximumResidentBytes=row['maximumResidentBytes'],
                          currentMaximumLoadMilliseconds=row['maximumLoadMilliseconds'],
                          currentSnapshotBytes=row['snapshotBytes'],
                          fitsDefaultFileBudget=row['fitsDefaultFileBudget'],
                          assessmentApplies=applies, exploratoryHostTargetsMet=budget if applies else None))
    native_manifest = json.loads((lifecycle / 'manifest.json').read_text())
    native_runs = json.loads((lifecycle / 'runs.json').read_text())
    native = LIFECYCLE.summarize(native_runs, native_manifest['workload'])
    if native != json.loads((lifecycle / 'summary.json').read_text()):
        raise ValueError('Saved lifecycle summary does not match raw samples')
    return dict(schemaVersion=1, scope='M6-04 observational macOS host performance pass',
                retrievalWorkloadSHA256=current_manifest['workloadSHA256'],
                exploratoryRetrievalTargetsMet=all(c['exploratoryHostTargetsMet']
                    for c in cells if c['assessmentApplies']),
                environmentChangedFields=[k for k in current_manifest['host']
                    if current_manifest['host'][k] != before_manifest['host'].get(k)],
                attribution='Descriptive observations across host/OS/build contexts, not a causal optimization claim',
                cells=cells, lifecycle=native,
                systemModelColdLoadVerified=False, systemModelUnloadVerified=False,
                phoneResourceOrEnergyAcceptance=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--current', type=Path, required=True)
    parser.add_argument('--lifecycle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to overwrite comparison evidence')
    report = compare(args.baseline, args.current, args.lifecycle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    if not report['exploratoryRetrievalTargetsMet'] or not report['lifecycle']['complete']:
        raise SystemExit('Review incomplete or host target exceeded; inspect retained evidence')
    print('Pinned retrieval host targets met; native lifecycle samples complete. '
          'Cold system-model load, forced unload and phone energy remain unclaimed.')


if __name__ == '__main__':
    main()
