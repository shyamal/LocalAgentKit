"""Fresh-process native lifecycle observations; never fabricate cold-load/unload metrics."""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import random
import signal
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('retrieval_measurement', ROOT / 'Benchmarks/RetrievalScale/run.py')
RESOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RESOURCE)
PREFIX = 'LOCALAGENTKIT_MODEL_REPORT '


def validate(report, mode, workload):
    if report.get('schemaVersion') != 1 or report.get('mode') != mode:
        raise ValueError('Wrong lifecycle report identity')
    if report.get('unloadSupported') is not False or report.get('unloadMilliseconds') is not None:
        raise ValueError('System model unload must remain unavailable, not a measured duration')
    expected_wait = workload['prewarmWaitMilliseconds'] if mode == 'prewarmed' else 0
    if report.get('prewarmWaitMilliseconds') != expected_wait:
        raise ValueError('Wrong prewarm protocol')
    samples = report['samples']
    if mode == 'control' and (samples or any(report.get(k) is not None for k in (
            'constructionMilliseconds', 'prewarmDispatchMilliseconds',
            'firstValidResponseFromConstructionMilliseconds'))):
        raise ValueError('Control must not construct/prewarm/generate')
    if mode != 'control' and not 1 <= len(samples) <= workload['responsesPerProcess']:
        raise ValueError('Missing response attempts')
    for index, sample in enumerate(samples):
        if sample['index'] != index or sample['status'] not in (
                'valid', 'textMismatch', 'refused', 'unexpectedResponse', 'modelUnavailable',
                'error', 'thermalStop'):
            raise ValueError('Malformed response status/index')
        value = sample['milliseconds']
        if isinstance(value, bool) or not math.isfinite(value) or value < 0 or value > workload['processTimeoutSeconds'] * 1000:
            raise ValueError('Invalid response duration')
        if sample['thermal'] not in ('nominal', 'fair', 'serious', 'critical', 'unknown'):
            raise ValueError('Invalid thermal sample')
        if index < len(samples) - 1 and sample['status'] != 'valid':
            raise ValueError('Generation continued after a failed sample')
    for field in ('constructionMilliseconds', 'prewarmDispatchMilliseconds',
                  'firstValidResponseFromConstructionMilliseconds'):
        value = report.get(field)
        if value is not None and (isinstance(value, bool) or not math.isfinite(value) or value < 0
                                  or value > workload['processTimeoutSeconds'] * 1000):
            raise ValueError('Invalid lifecycle timing')
    if mode != 'control' and report.get('constructionMilliseconds') is None:
        raise ValueError('Missing provider construction timing')
    if mode == 'prewarmed' and report.get('prewarmDispatchMilliseconds') is None:
        raise ValueError('Missing prewarm dispatch timing')
    if mode != 'control' and samples[0]['status'] == 'valid':
        total = report.get('firstValidResponseFromConstructionMilliseconds')
        if total is None or total < samples[0]['milliseconds'] or total < expected_wait:
            raise ValueError('Missing first-response time including setup/wait')
    for field in ('openingFootprintBytes', 'afterProviderScopeFootprintBytes'):
        if report.get(field) is not None and (type(report[field]) is not int or report[field] <= 0):
            raise ValueError('Invalid sampled footprint')
    return report


def summarize(runs, workload):
    for row in runs:
        if row['mode'] not in workload['modes'] or type(row['repetition']) is not int:
            raise ValueError('Unknown mode or malformed repetition')
        validate(row, row['mode'], workload)
        for key in ('maximumResidentBytes', 'peakFootprintBytes'):
            if type(row.get(key)) is not int or row[key] <= 0:
                raise ValueError('Missing process high-water memory')
    complete = True
    groups = []
    for mode in workload['modes']:
        rows = [row for row in runs if row['mode'] == mode]
        if len(rows) != workload['repetitions'] or {r['repetition'] for r in rows} != set(range(workload['repetitions'])):
            raise ValueError('Missing/duplicate process repetition')
        valid = [r for r in rows if mode == 'control' or (
            len(r['samples']) == workload['responsesPerProcess'] and all(s['status'] == 'valid'
            and s['thermal'] in ('nominal', 'fair') for s in r['samples']))]
        complete = complete and len(valid) == len(rows)
        first = [r['samples'][0]['milliseconds'] for r in valid if r['samples']]
        later = [s['milliseconds'] for r in valid for s in r['samples'][1:]]
        inclusive = [r['firstValidResponseFromConstructionMilliseconds'] for r in valid if r['samples']]
        groups.append(dict(mode=mode, processes=len(rows), validProcesses=len(valid),
                           firstResponseSamples=len(first), laterResponseSamples=len(later),
                           firstResponseP50Milliseconds=RESOURCE.percentile(first, .5) if first else None,
                           firstResponseP95Milliseconds=RESOURCE.percentile(first, .95) if first else None,
                           laterResponseP50Milliseconds=RESOURCE.percentile(later, .5) if later else None,
                           laterResponseP95Milliseconds=RESOURCE.percentile(later, .95) if later else None,
                           inclusiveFirstResponseP50Milliseconds=RESOURCE.percentile(inclusive, .5) if inclusive else None,
                           maximumResidentBytes=max(r['maximumResidentBytes'] for r in rows),
                           peakFootprintBytes=max(r['peakFootprintBytes'] for r in rows)))
    return dict(schemaVersion=1, complete=complete, groups=groups, unloadSupported=False,
                interpretation=workload['interpretation'])


def main():
    def stop_owned_process(signum, frame):
        raise KeyboardInterrupt('Lifecycle runner interrupted')
    signal.signal(signal.SIGTERM, stop_owned_process)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        raise ValueError('Refusing to overwrite measurements')
    workload_bytes = (HERE / 'workload.json').read_bytes()
    workload = json.loads(workload_bytes)
    sources = [HERE / 'Package.swift', HERE / 'Sources/ModelLifecycle/main.swift', Path(__file__).resolve(),
               ROOT / 'Sources/LocalAgentKitProviders/FoundationModel/FoundationModelProvider.swift',
               ROOT / 'Sources/LocalAgentKitProviders/FoundationModel/FoundationModelSessionAdapter.swift']
    manifest = dict(schemaVersion=1, workload=workload,
                    workloadSHA256=hashlib.sha256(workload_bytes).hexdigest(),
                    sourceSHA256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                    binarySHA256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                    sdkCommit=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
                    host=dict(os=subprocess.check_output(['sw_vers'], text=True).strip(),
                              architecture=platform.machine(),
                              cpu=subprocess.check_output(['sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip(),
                              swift=subprocess.check_output(['swift', '--version'], text=True).strip()),
                    scope='Native synthetic prompt; no user data. Caller peaks are not total model memory.')
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    runs = []
    for repetition in range(workload['repetitions']):
        modes = list(workload['modes'])
        random.Random(workload['seed'] + repetition).shuffle(modes)
        for mode in modes:
            process = subprocess.Popen(['/usr/bin/time', '-l', str(binary), mode,
                                        str(workload['responsesPerProcess'])], start_new_session=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                stdout, stderr = process.communicate(timeout=workload['processTimeoutSeconds'])
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate()
                (args.output / 'failure.json').write_text(json.dumps(dict(mode=mode, repetition=repetition,
                    status='timeout', stdout=stdout, stderr=stderr), indent=2) + '\n')
                raise RuntimeError('Native process timed out; owned process group stopped; protocol incomplete')
            except BaseException:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
                raise
            name = f'{repetition}-{mode}'
            (args.output / (name + '.stdout')).write_text(stdout)
            (args.output / (name + '.stderr')).write_text(stderr)
            lines = [line[len(PREFIX):] for line in stdout.splitlines() if line.startswith(PREFIX)]
            if process.returncode or len(lines) != 1:
                raise RuntimeError('Native process failed or omitted its report: ' + name)
            report = validate(json.loads(lines[0]), mode, workload)
            runs.append(dict(report, repetition=repetition, **RESOURCE.memory_metrics(stderr)))
            (args.output / 'runs.json').write_text(json.dumps(runs, indent=2, sort_keys=True) + '\n')
            print(name, [s['status'] for s in report['samples']], flush=True)
    summary = summarize(runs, workload)
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')
    if not summary['complete']:
        raise SystemExit('Native lifecycle protocol incomplete; inspect raw statuses, not just timings')


if __name__ == '__main__':
    main()
