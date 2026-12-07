import copy
import importlib.util
import os
import json
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).parents[1] / 'check-public-api.py'
SPEC = importlib.util.spec_from_file_location('public_api_freeze', SCRIPT)
API = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(API)


class PublicAPIFreezeTests(unittest.TestCase):
    def baseline(self):
        return dict(schemaVersion=1, contract=API.CONTRACT, platform='macos',
                    package=dict(products=['Core'], platforms=[dict(platformName='macos', version='26.4')],
                                 toolsVersion={'_version': '6.2.0'}),
                    provenance=dict(compiler='old toolchain'),
                    modules={'Core': dict(platform={'architecture': 'arm64'}, symbols=[
                        dict(path='Item.value', declaration='var value: Int { get }',
                             kind='swift.property', conformances=[], inheritsFrom=[], availability=[])])})

    def test_unchanged_api_and_provenance_only_change_pass(self):
        old = self.baseline()
        new = copy.deepcopy(old)
        new['provenance'] = dict(compiler='new toolchain')
        self.assertEqual(API.differences(old, new), [])

    def test_removal_and_addition_both_require_review(self):
        for operation in ['remove', 'add']:
            old = self.baseline()
            new = copy.deepcopy(old)
            entries = new['modules']['Core']['symbols']
            if operation == 'remove':
                entries.clear()
            else:
                extra = copy.deepcopy(entries[0])
                extra['path'] = 'Item.extra'
                entries.append(extra)
            self.assertTrue(API.differences(old, new))

    def test_signature_setter_async_actor_and_default_changes_require_review(self):
        for declaration in ['var value: String { get }', 'var value: Int { get set }',
                            '@MainActor var value: Int { get }', 'func value() async -> Int',
                            'func value(limit: Int = 10) -> Int']:
            old = self.baseline()
            new = copy.deepcopy(old)
            new['modules']['Core']['symbols'][0]['declaration'] = declaration
            self.assertTrue(API.differences(old, new))

    def test_conformance_inheritance_and_availability_changes_require_review(self):
        for key, value in [('conformances', ['Swift.Sendable']), ('inheritsFrom', ['Base']),
                           ('availability', [{'domain': 'iOS', 'introduced': {'major': 27}}])]:
            old = self.baseline()
            new = copy.deepcopy(old)
            new['modules']['Core']['symbols'][0][key] = value
            self.assertTrue(API.differences(old, new))

    def test_product_floor_tools_and_contract_changes_require_review(self):
        for key, value in [('products', ['Core', 'New']),
                           ('platforms', [{'platformName': 'macos', 'version': '27.0'}]),
                           ('toolsVersion', {'_version': '6.3.0'})]:
            old = self.baseline()
            new = copy.deepcopy(old)
            new['package'][key] = value
            self.assertTrue(API.differences(old, new))
        for key, value in [('contract', 'replacement'), ('platform', 'ios'), ('schemaVersion', 2)]:
            old = self.baseline()
            new = copy.deepcopy(old)
            new[key] = value
            self.assertTrue(API.differences(old, new))

    def test_module_and_target_changes_require_review(self):
        old = self.baseline()
        new = copy.deepcopy(old)
        new['modules'] = {}
        self.assertTrue(API.differences(old, new))
        new = copy.deepcopy(old)
        new['modules']['Core']['platform']['architecture'] = 'x86_64'
        self.assertTrue(API.differences(old, new))

    def test_normalization_ignores_file_relocation_and_order_not_api(self):
        entry = self.baseline()['modules']['Core']['symbols'][0]
        old = dict(modules={'Core': dict(platform={}, symbols=[dict(entry, source='Core/A.swift')])})
        new = dict(modules={'Core': dict(platform={}, symbols=[dict(entry, source='Core/B.swift')])})
        self.assertEqual(API.normalize(old), API.normalize(new))
        new['modules']['Core']['symbols'][0]['declaration'] = 'var value: Int { get set }'
        self.assertNotEqual(API.normalize(old), API.normalize(new))

    def test_recording_is_forbidden_in_ci_before_any_build(self):
        result = subprocess.run([sys.executable, str(SCRIPT), '--platform', 'macos',
                                 '--record', '--baseline', '/tmp/must-not-be-written.json'],
                                capture_output=True, text=True, env=dict(os.environ, CI='true'))
        self.assertEqual(result.returncode, 2)
        self.assertIn('forbidden in CI', result.stderr)

    def test_recording_requires_explicit_baseline_before_any_build(self):
        env = dict(os.environ)
        env.pop('CI', None)
        result = subprocess.run([sys.executable, str(SCRIPT), '--platform', 'macos', '--record'],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 2)
        self.assertIn('explicit local --baseline', result.stderr)

    def test_actual_accessor_exposure_is_checked_even_if_graph_spelling_is_unchanged(self):
        old = self.baseline()
        old['modules']['Core']['symbols'][0]['accessors'] = ['get']
        new = copy.deepcopy(old)
        new['modules']['Core']['symbols'][0]['accessors'] = ['get', 'set']
        self.assertTrue(API.differences(old, new))

    def test_digester_accessor_mapping_and_inherited_defaults(self):
        tree = {'children': [{'kind': 'Var', 'usr': 'original',
                             'accessors': [{'accessorKind': 'get'}]}]}
        accessors = API.accessor_map(tree)
        self.assertEqual(accessors, {'original': ['get']})
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            graph = {'module': {'name': 'Core'}, 'symbols': [{
                'kind': {'identifier': 'swift.property'}, 'pathComponents': ['Item', 'value'],
                'declarationFragments': [{'spelling': 'var value: Int { get set }'}],
                'identifier': {'precise': 'original::SYNTHESIZED::type'}}]}
            (root / 'Core.symbols.json').write_text(json.dumps(graph))
            entry = {'path': 'Item.value', 'declaration': 'var value: Int { get set }',
                     'kind': 'swift.property', 'compilerIdentifier': 'original::SYNTHESIZED::type'}
            report = {'modules': {'Core': {'symbols': [entry]}}}
            API.add_compiler_details(report, root, 'Core', accessors)
            self.assertEqual(entry['accessors'], ['get'])
            with self.assertRaises(ValueError):
                API.add_compiler_details(report, root, 'Core', {})

    def test_hidden_generic_and_conditional_extension_constraints_require_review(self):
        old = self.baseline()
        for key in ['generics', 'extensionContext']:
            new = copy.deepcopy(old)
            new['modules']['Core']['symbols'][0][key] = {
                'constraints': [{'kind': 'conformance', 'lhs': 'Self', 'rhs': 'Sendable'}]}
            self.assertTrue(API.differences(old, new))


if __name__ == '__main__':
    unittest.main()
