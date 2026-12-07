import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    'public_api_inventory', Path(__file__).parents[1] / 'public-api-inventory.py')
API = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(API)


class PublicAPIInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.module = 'LocalAgentKitCore'
        self.sources = self.root / 'Sources'

    def symbol(self, name='Item', access='public', location=True, module=None):
        value = dict(identifier={'precise': name}, pathComponents=[name],
                     kind={'identifier': 'swift.struct'}, accessLevel=access,
                     declarationFragments=[{'spelling': f'struct {name}'}])
        if location:
            value['location'] = {'uri': (self.sources / (module or self.module) / 'A.swift').as_uri()}
        return value

    def write(self, symbols, filename=None, module=None):
        (self.root / (filename or self.module + '.symbols.json')).write_text(json.dumps(
            {'module': {'name': module or self.module}, 'symbols': symbols}))

    def report(self):
        return API.inventory(self.root, self.sources, (self.module,))

    def test_excludes_internal_imported_and_synthesized_without_leaking_checkout_path(self):
        self.write([self.symbol(), self.symbol('Internal', 'internal'),
                    self.symbol('Imported', module='Other'), self.symbol('Synthesized', location=False)])
        report = self.report()
        self.assertEqual(report['modules'][self.module]['count'], 1)
        self.assertNotIn(self.temp.name, json.dumps(report))
        self.assertFalse(report['compatibilityGuarantee'])

    def test_includes_extension_members_deduplicates_and_sorts(self):
        self.write([self.symbol('Z'), self.symbol('A')])
        self.write([self.symbol('A'), self.symbol('Extension')], self.module + '@Swift.symbols.json')
        entries = self.report()['modules'][self.module]['symbols']
        self.assertEqual([v['path'] for v in entries], ['A', 'Extension', 'Z'])

    def test_missing_or_wrong_module_graph_fails(self):
        with self.assertRaises(ValueError):
            self.report()
        self.write([], module='Wrong')
        with self.assertRaises(ValueError):
            self.report()

    def test_conflicting_declarations_fail(self):
        self.write([self.symbol()])
        changed = self.symbol()
        changed['declarationFragments'] = [{'spelling': 'class Item'}]
        self.write([changed], self.module + '@Swift.symbols.json')
        with self.assertRaises(ValueError):
            self.report()

    def test_only_placeholder_may_have_no_authored_symbols(self):
        self.write([])
        with self.assertRaises(ValueError):
            self.report()
        self.write([], 'LocalAgentKitAppIntents.symbols.json', 'LocalAgentKitAppIntents')
        value = API.inventory(self.root, self.sources, ('LocalAgentKitAppIntents',))
        self.assertEqual(value['modules']['LocalAgentKitAppIntents']['count'], 0)

    def test_conformances_and_availability_are_retained(self):
        symbol = self.symbol()
        symbol['availability'] = [{'domain': 'iOS', 'introduced': {'major': 27}}]
        self.write([symbol])
        path = self.root / (self.module + '.symbols.json')
        graph = json.loads(path.read_text())
        graph['relationships'] = [dict(kind='conformsTo', source='Item', target='protocol-id',
                                       targetFallback='Swift.Sendable')]
        path.write_text(json.dumps(graph))
        entry = self.report()['modules'][self.module]['symbols'][0]
        self.assertEqual(entry['conformances'], ['Swift.Sendable'])
        self.assertEqual(entry['availability'][0]['domain'], 'iOS')


if __name__ == '__main__':
    unittest.main()
