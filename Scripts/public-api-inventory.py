#!/usr/bin/env python3
"""Inventory source-authored exported library declarations from fresh Swift symbol graphs.

This is a review artifact, not an API/ABI freeze or an automatic compatibility verdict.
Extract graphs first with swift package dump-symbol-graph --minimum-access-level public.
"""
import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
MODULES = tuple('LocalAgentKit' + area for area in
                ('Core', 'Runtime', 'Providers', 'Tools', 'SwiftUI', 'Testing', 'AppIntents'))


def inventory(directory, source_root=ROOT / 'Sources', modules=MODULES, include_identifiers=False):
    result = {}
    for module in modules:
        primary = directory / (module + '.symbols.json')
        if not primary.is_file():
            raise ValueError(f'Missing symbol graph for {module}')
        symbols = {}
        relationships = []
        names = {}
        platform = None
        for path in [primary, *sorted(directory.glob(module + '@*.symbols.json'))]:
            graph = json.loads(path.read_text())
            if graph['module']['name'] != module:
                raise ValueError(f'Unexpected module identity in {path.name}')
            if platform is None:
                platform = graph['module'].get('platform', {})
            relationships.extend(graph.get('relationships', []))
            names.update({s['identifier']['precise']: '.'.join(s['pathComponents'])
                          for s in graph['symbols']})
            for symbol in graph['symbols']:
                if symbol.get('accessLevel') not in ('public', 'open'):
                    continue
                uri = urlparse(symbol.get('location', {}).get('uri', ''))
                if uri.scheme != 'file':
                    continue
                source = Path(unquote(uri.path))
                if not source.is_relative_to(source_root / module):
                    continue
                entry = dict(path='.'.join(symbol['pathComponents']),
                             declaration=''.join(f['spelling'] for f in
                                                 symbol.get('declarationFragments', [])),
                             kind=symbol['kind']['identifier'],
                             source=source.relative_to(source_root).as_posix())
                if include_identifiers:
                    entry['compilerIdentifier'] = symbol['identifier']['precise']
                if symbol.get('availability'):
                    entry['availability'] = symbol['availability']
                key = symbol['identifier']['precise']
                if key in symbols and symbols[key] != entry:
                    raise ValueError(f'Conflicting declaration for {entry["path"]}')
                symbols[key] = entry
        for relationship in relationships:
            if relationship['kind'] not in ('conformsTo', 'inheritsFrom'):
                continue
            entry = symbols.get(relationship['source'])
            if entry is None:
                continue
            target = relationship.get('targetFallback') or names.get(relationship['target'])
            if target is None:
                target = relationship['target']
            field = 'conformances' if relationship['kind'] == 'conformsTo' else 'inheritsFrom'
            entry.setdefault(field, []).append(target)
        for entry in symbols.values():
            for field in ('conformances', 'inheritsFrom'):
                if field in entry:
                    entry[field] = sorted(set(entry[field]))
        entries = sorted(symbols.values(), key=lambda e: (e['source'], e['path'], e['declaration']))
        if not entries and module != 'LocalAgentKitAppIntents':
            raise ValueError(f'No authored public declarations for {module}')
        result[module] = dict(platform=platform, count=len(entries), symbols=entries)
    return dict(schemaVersion=1, scope='Source-authored public library API; compiler/SDK-specific',
                compatibilityGuarantee=False, modules=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graph_directory', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = inventory(args.graph_directory)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    for module, data in report['modules'].items():
        print(f'{module}: {data["count"]} authored public declarations')


if __name__ == '__main__':
    main()
