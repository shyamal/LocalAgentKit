import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('model_lifecycle', ROOT / 'Benchmarks/ModelLifecycle/run.py')
BENCH = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BENCH)


class ModelLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.workload = json.loads((ROOT / 'Benchmarks/ModelLifecycle/workload.json').read_text())
        self.workload['repetitions'] = 1

    def row(self, mode):
        wait = 2000 if mode == 'prewarmed' else 0
        value = dict(schemaVersion=1, mode=mode, repetition=0, prewarmWaitMilliseconds=wait,
                     unloadSupported=False, samples=[], maximumResidentBytes=100, peakFootprintBytes=50)
        if mode != 'control':
            value['constructionMilliseconds'] = 1
            value['firstValidResponseFromConstructionMilliseconds'] = wait + 11
            if mode == 'prewarmed':
                value['prewarmDispatchMilliseconds'] = 1
            value['samples'] = [dict(index=i, milliseconds=10, status='valid', thermal='nominal')
                                for i in range(self.workload['responsesPerProcess'])]
        return value

    def test_valid_processes_preserve_denominators_and_setup_cost(self):
        report = BENCH.summarize([self.row(m) for m in self.workload['modes']], self.workload)
        self.assertTrue(report['complete'])
        prewarm = report['groups'][2]
        self.assertEqual(prewarm['firstResponseSamples'], 1)
        self.assertEqual(prewarm['laterResponseSamples'], 3)
        self.assertEqual(prewarm['inclusiveFirstResponseP50Milliseconds'], 2011)
        self.assertFalse(report['unloadSupported'])

    def test_unavailable_results_do_not_become_fast_successes(self):
        rows = [self.row(m) for m in self.workload['modes']]
        rows[1]['samples'] = [dict(index=0, milliseconds=1, status='modelUnavailable', thermal='nominal')]
        rows[1].pop('firstValidResponseFromConstructionMilliseconds')
        report = BENCH.summarize(rows, self.workload)
        self.assertFalse(report['complete'])
        self.assertEqual(report['groups'][1]['validProcesses'], 0)
        self.assertIsNone(report['groups'][1]['firstResponseP95Milliseconds'])

    def test_wrong_units_nonfinite_values_and_false_unload_are_rejected(self):
        for value in [182502916000, float('inf'), float('nan'), -1, True]:
            row = self.row('lazy')
            row['samples'][0]['milliseconds'] = value
            with self.assertRaises(ValueError):
                BENCH.validate(row, 'lazy', self.workload)
        for key, value in [('unloadSupported', True), ('unloadMilliseconds', 0)]:
            row = self.row('lazy'); row[key] = value
            with self.assertRaises(ValueError):
                BENCH.validate(row, 'lazy', self.workload)

    def test_missing_duplicate_unknown_cases_and_memory_fail(self):
        rows = [self.row(m) for m in self.workload['modes']]
        for broken in [rows[:-1], rows + [rows[0]], rows + [dict(rows[0], mode='unknown')]]:
            with self.assertRaises(ValueError):
                BENCH.summarize(broken, self.workload)
        rows[0].pop('maximumResidentBytes')
        with self.assertRaises(ValueError):
            BENCH.summarize(rows, self.workload)

    def test_thermal_or_failed_sample_excludes_process_and_continuation_is_invalid(self):
        rows = [self.row(m) for m in self.workload['modes']]
        rows[1]['samples'][1]['thermal'] = 'serious'
        self.assertFalse(BENCH.summarize(rows, self.workload)['complete'])
        rows[1]['samples'][0]['status'] = 'error'
        with self.assertRaises(ValueError):
            BENCH.summarize(rows, self.workload)

    def test_prewarm_wait_must_be_included_in_first_ready_cost(self):
        row = self.row('prewarmed')
        row['firstValidResponseFromConstructionMilliseconds'] = 20
        with self.assertRaises(ValueError):
            BENCH.validate(row, 'prewarmed', self.workload)

    def test_retained_invalid_timing_run_stays_rejected(self):
        path = ROOT / 'Benchmarks/ModelLifecycle/results/macos-2026-12-07-invalid-timing/runs.json'
        rows = json.loads(path.read_text())
        bad = next(row for row in rows if row['mode'] != 'control')
        with self.assertRaises(ValueError):
            BENCH.validate(bad, bad['mode'], self.workload)


if __name__ == '__main__':
    unittest.main()
