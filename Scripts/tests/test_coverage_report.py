import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("sdk_coverage", ROOT / "Scripts/coverage_report.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


class CoverageGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = {}
        for module in CHECK.MODULES:
            file = self.root/"Sources"/module/"Example.swift"
            file.parent.mkdir(parents=True)
            file.write_text("import Foundation\n"*100)
            self.paths[module] = file

    def record(self, module, hits, path=None):
        return "SF:"+str(path or self.paths[module])+"\n"+"".join(f"DA:{line},{count}\n" for line,count in hits)+"end_of_record\n"

    def test_each_module_passes_and_duplicate_bundle_lines_are_unioned(self):
        core, runtime = CHECK.MODULES
        data = self.record(core, [(1, 1), (2, 0)])+self.record(core, [(1, 0), (2, 1)])+self.record(runtime, [(1, 1)])
        result = CHECK.analyze(data, self.root)
        self.assertTrue(result["passed"])
        self.assertEqual(result["combined"]["coverableLines"], 3)
        self.assertEqual(result["combined"]["coveredLines"], 3)

    def test_combined_green_cannot_hide_a_failing_module(self):
        core, runtime = CHECK.MODULES
        data = self.record(core, [(i, 1) for i in range(1, 101)])+self.record(runtime, [(1, 0)])
        result = CHECK.analyze(data, self.root)
        self.assertGreater(result["combined"]["percentage"], 98)
        self.assertFalse(result["passed"])
        self.assertFalse(result["modules"][runtime]["passed"])

    def test_empty_missing_and_wrong_repository_sources_fail_closed(self):
        for data in ["", self.record(CHECK.MODULES[0], [(1,1)]), "SF:/different/repo/Sources/LocalAgentKitCore/Fake.swift\nDA:1,1\n"]:
            with self.assertRaises(ValueError): CHECK.analyze(data, self.root)

    def test_nan_infinite_and_out_of_range_thresholds_are_rejected(self):
        for threshold in ["nan", "inf", "-inf", "bad", -1, 101]:
            with self.assertRaises(ValueError): CHECK.analyze("", self.root, threshold)

    def test_exact_floor_passes_without_rounding_up_below_it(self):
        core, runtime = CHECK.MODULES
        data = self.record(core, [(i, int(i<=80)) for i in range(1,101)])+self.record(runtime, [(1,1)])
        self.assertTrue(CHECK.analyze(data, self.root)["passed"])
        self.assertFalse(CHECK.analyze(data, self.root, 80.00001)["passed"])

    def test_malformed_gated_lines_and_missing_files_are_rejected(self):
        base = "SF:"+str(self.paths[CHECK.MODULES[0]])+"\n"
        for row in ["DA:0,1", "DA:1,-1", "DA:bad,2", "DA:1,nan", "DA:1", "DA:1,2,x,extra"]:
            with self.assertRaises(ValueError): CHECK.analyze(base+row, self.root)
        self.paths[CHECK.MODULES[0]].unlink()
        with self.assertRaises(ValueError): CHECK.analyze(base+"DA:1,1", self.root)

    def test_relative_and_absolute_source_aliases_are_not_double_counted(self):
        core, runtime = CHECK.MODULES
        relative = self.paths[core].relative_to(self.root)
        data = self.record(core, [(1,1)])+self.record(core, [(1,1)], relative)+self.record(runtime, [(1,1)])
        self.assertEqual(CHECK.analyze(data, self.root)["combined"]["coverableLines"],2)

    def test_cli_writes_failing_report_but_does_not_overwrite_it(self):
        core, runtime = CHECK.MODULES
        data = self.root/"coverage.lcov"
        data.write_text(self.record(core, [(1,1)])+self.record(runtime, [(1,0)]))
        report = self.root/"report.json"
        args = [str(data), "--source-root", str(self.root), "--report", str(report)]
        self.assertEqual(CHECK.main(args),1)
        previous = report.read_bytes()
        self.assertFalse(json.loads(previous)["passed"])
        self.assertEqual(CHECK.main(args),2)
        self.assertEqual(report.read_bytes(),previous)

    def test_cli_invalid_evidence_creates_no_report(self):
        data = self.root/"bad.lcov";data.write_text("")
        report = self.root/"none.json"
        self.assertEqual(CHECK.main([str(data),"--source-root",str(self.root),"--report",str(report)]),2)
        self.assertFalse(report.exists())
