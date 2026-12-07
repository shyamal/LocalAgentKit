import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('performance_pass', ROOT / 'Benchmarks/PerformancePass/compare.py')
PASS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PASS)
BASE = ROOT / 'Benchmarks/RetrievalScale/results/macos-compact-2026-11-12'
CURRENT = ROOT / 'Benchmarks/RetrievalScale/results/macos-production-pass-2026-12-07'
MODEL = ROOT / 'Benchmarks/ModelLifecycle/results/macos-2026-12-07'


class PerformancePassTests(unittest.TestCase):
    def clone(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        for name in ['manifest.json', 'runs.json', 'summary.json']:
            (directory / name).write_bytes((CURRENT / name).read_bytes())
        return directory

    def test_retained_comparison_replays_from_raw_measurements(self):
        actual = PASS.compare(BASE, CURRENT, MODEL)
        expected = json.loads((ROOT / 'Benchmarks/PerformancePass/results/2026-12-07.json').read_text())
        self.assertEqual(actual, expected)
        self.assertTrue(actual['exploratoryRetrievalTargetsMet'])
        self.assertTrue(actual['lifecycle']['complete'])
        self.assertFalse(actual['systemModelColdLoadVerified'])
        self.assertFalse(actual['systemModelUnloadVerified'])
        self.assertFalse(actual['phoneResourceOrEnergyAcceptance'])

    def test_unmatched_workloads_are_not_pooled(self):
        directory = self.clone()
        path = directory / 'manifest.json'; value = json.loads(path.read_text())
        value['workloadSHA256'] = 'different'; path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            PASS.compare(BASE, directory, MODEL)

    def test_edited_summary_cannot_replace_raw_evidence(self):
        directory = self.clone()
        path = directory / 'summary.json'; value = json.loads(path.read_text())
        value[0]['queryP95Milliseconds'] = 0; path.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            PASS.retrieval(directory)

    def test_missing_query_or_preparation_process_cannot_qualify(self):
        for field in ['runs', 'preparations']:
            directory = self.clone()
            path = directory / 'runs.json'; value = json.loads(path.read_text())
            value[field].pop(); path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                PASS.retrieval(directory)


if __name__ == '__main__':
    unittest.main()
