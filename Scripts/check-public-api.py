#!/usr/bin/env python3
"""Compare fresh compiler exports with the reviewed API freeze. Never records in CI.

The check is an exact review gate, not a Swift source/ABI compatibility prover.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform as host
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('api_inventory', ROOT / 'Scripts/public-api-inventory.py')
API = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(API)
CONTRACT = '1.0-candidate-2026-12-07'


def command(arguments):
    result = subprocess.run(arguments, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def normalize(report):
    modules = {}
    for module, data in report['modules'].items():
        entries = []
        for symbol in data['symbols']:
            entry = {key: symbol[key] for key in ('path', 'declaration', 'kind')}
            for key in ('conformances', 'inheritsFrom'):
                entry[key] = sorted(set(symbol.get(key, [])))
            for key in ('generics', 'extensionContext'):
                if symbol.get(key):
                    entry[key] = symbol[key]
            entry['accessors'] = sorted(set(symbol.get('accessors', [])))
            entry['availability'] = sorted(symbol.get('availability', []), key=lambda v: json.dumps(v, sort_keys=True))
            entries.append(entry)
        modules[module] = dict(platform=data['platform'], symbols=sorted(entries,
            key=lambda e: json.dumps(e, sort_keys=True)))
    return modules


def differences(baseline, current):
    problems = []
    for key in ('schemaVersion', 'contract', 'platform', 'package'):
        if baseline.get(key) != current.get(key):
            problems.append(f'{key} differs; review contract, product, deployment and tools requirements')
    old, new = baseline.get('modules', {}), current.get('modules', {})
    if set(old) != set(new):
        problems.append('Exported module set changed')
    for module in sorted(set(old) & set(new)):
        if old[module]['platform'] != new[module]['platform']:
            problems.append(f'{module}: target platform changed')
        before = {json.dumps(v, sort_keys=True) for v in old[module]['symbols']}
        after = {json.dumps(v, sort_keys=True) for v in new[module]['symbols']}
        for label, entries in [('removed/changed', before - after), ('added/changed', after - before)]:
            for entry in sorted(entries):
                value = json.loads(entry)
                problems.append(f'{module}: {label}: {value["path"]}: {value["declaration"]}')
    return problems


def accessor_map(tree):
    result = {}
    def visit(node):
        if isinstance(node, dict):
            if node.get('kind') == 'Var' and 'usr' in node:
                result[node['usr']] = sorted(set(a['accessorKind'] for a in node.get('accessors', [])
                                                  if 'accessorKind' in a))
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)
    visit(tree)
    return result


def add_compiler_details(inventory, directory, module, accessors):
    details = {}
    for path in directory.glob(module + '*.symbols.json'):
        graph = json.loads(path.read_text())
        if graph['module']['name'] != module:
            continue
        for symbol in graph['symbols']:
            details[symbol['identifier']['precise']] = symbol
    for entry in inventory['modules'][module]['symbols']:
        usr = entry['compilerIdentifier']
        if usr not in details:
            raise ValueError(f'Missing compiler declaration for {module}.{entry["path"]}')
        symbol = details[usr]
        entry['generics'] = symbol.get('swiftGenerics', {})
        entry['extensionContext'] = symbol.get('swiftExtension', {})
        if not entry['kind'].endswith('property'):
            continue
        if '::SYNTHESIZED::' in usr:
            usr = usr.split('::SYNTHESIZED::', 1)[0]
        if usr not in accessors:
            raise ValueError(f'Missing accessor evidence for {module}.{entry["path"]}')
        entry['accessors'] = accessors[usr]


def capture(platform, ios_scratch):
    sdk = 'macosx' if platform == 'macos' else 'iphoneos'
    sdk_path = command(['xcrun', '--sdk', sdk, '--show-sdk-path'])
    package = json.loads(command(['swift', 'package', 'dump-package']))
    manifest = dict(products=sorted(p['name'] for p in package['products'] if 'library' in p['type']),
                    platforms=sorted(package['platforms'], key=lambda v: v['platformName']),
                    toolsVersion=package['toolsVersion'])
    if set(manifest['products']) != set(API.MODULES):
        raise ValueError('Library product set differs from the reviewed seven modules')
    with tempfile.TemporaryDirectory(prefix='lak-api-graphs-') as temporary:
        platform_name = 'macos' if platform == 'macos' else 'ios'
        floor = next(p['version'] for p in package['platforms'] if p['platformName'] == platform_name)
        triple = (host.machine() + '-apple-macosx' if platform == 'macos' else 'arm64-apple-ios') + floor
        options = [] if platform == 'macos' else [
            '--triple', triple, '--sdk', sdk_path, '--scratch-path', str(ios_scratch)]
        for module in API.MODULES:
            command(['swift', 'build', '--target', module, *options])
        products = command(['swift', 'build', '--show-bin-path', *options])
        directory = Path(temporary)
        for module in API.MODULES:
            command(['xcrun', 'swift-symbolgraph-extract', '-module-name', module,
                     '-target', triple, '-sdk', sdk_path, '-I', products, '-F', products,
                     '-minimum-access-level', 'public', '-output-dir', str(directory)])
        inventory = API.inventory(directory, include_identifiers=True)
        # Symbol graphs can print private(set) observable properties as { get set }.
        # The digester supplies the actual externally visible accessor set.
        for module in API.MODULES:
            digest = Path(temporary) / (module + '.api.json')
            command(['xcrun', 'swift-api-digester', '-dump-sdk', '-module', module,
                     '-target', triple, '-sdk', sdk_path, '-I', products, '-F', products,
                     '-o', str(digest)])
            add_compiler_details(inventory, directory, module, accessor_map(json.loads(digest.read_text())))
    return dict(schemaVersion=1, contract=CONTRACT, platform=platform, package=manifest,
                provenance=dict(compiler=command(['swift', '--version']),
                                sdkVersion=command(['xcrun', '--sdk', sdk, '--show-sdk-version'])),
                modules=normalize(inventory))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=['macos', 'ios'], required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record', action='store_true', help='Explicit local capture for human review')
    parser.add_argument('--ios-scratch', type=Path, default=ROOT / '.build/api-ios')
    args = parser.parse_args()
    if args.record and (os.environ.get('CI') or args.baseline is None):
        parser.error('Recording requires an explicit local --baseline and is forbidden in CI')
    path = args.baseline or ROOT / 'API/1.0-candidate' / (args.platform + '.json')
    current = capture(args.platform, args.ios_scratch)
    if args.record:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(current, indent=2, sort_keys=True) + '\n')
        print(f'Recorded {args.platform} candidate for review: {path}')
        return
    baseline = json.loads(path.read_text())
    problems = differences(baseline, current)
    for problem in problems:
        print(problem)
    if problems:
        raise SystemExit('API changed: review compatibility and migration; do not blindly regenerate the baseline.')
    count = sum(len(v['symbols']) for v in current['modules'].values())
    print(f'API freeze passed: {args.platform}, {count} declarations, seven products. '
          'This is an exact review gate, not an ABI or behavioral proof.')


if __name__ == '__main__':
    main()
