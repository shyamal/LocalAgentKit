"""Offline contribution-ledger fixtures; no real community/adoption claims."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("community", Path(__file__).parents[1] / "community_metrics.py")
METRIC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(METRIC)
ROOT = Path(__file__).resolve().parents[2]


class CommunityMetricTests(unittest.TestCase):
    def ledger(self):
        return {"schemaVersion": 1, "repository": "shyamal/LocalAgentKit",
                "launch": {"date": "2026-01-31", "evidence": "https://github.com/shyamal/LocalAgentKit/releases/tag/1.0.0"},
                "reviewedThrough": None, "contributions": []}

    def entry(self, identity="ExampleTool", **changes):
        return {"id": identity, "kind": "tool", "affiliation": "community", "reviewed": True,
                "pullRequest": "https://github.com/shyamal/LocalAgentKit/pull/1", "mergedOn": "2026-02-01", **changes}

    def test_checked_in_unlaunched_ledger_is_unknown_not_zero_adoption(self):
        ledger = json.loads((ROOT / "docs/adoption/community-contributions.json").read_text())
        report = METRIC.analyze(ledger, "2026-12-09")
        self.assertEqual(report["windowStatus"], "not-started")
        self.assertIsNone(report["observedCounts"])
        self.assertFalse(report["censusVerified"])

    def test_distinct_capabilities_in_one_pr_count_separately(self):
        ledger = self.ledger()
        ledger["contributions"] = [self.entry(), self.entry("OtherModel", kind="model-provider")]
        report = METRIC.analyze(ledger, "2026-03-01")
        self.assertEqual(report["observedCounts"], {"tools": 1, "modelProviders": 1, "total": 2})
        self.assertEqual(report["windowStatus"], "in-progress")

    def test_noncommunity_unreviewed_and_other_kinds_are_excluded(self):
        for changes in [{"affiliation": "maintainer"}, {"affiliation": "bot"},
                        {"affiliation": "unknown"}, {"reviewed": False}, {"kind": "other"}, {"mergedOn": None}]:
            ledger = self.ledger(); ledger["contributions"] = [self.entry(**changes)]
            report = METRIC.analyze(ledger, "2026-03-01")
            self.assertEqual(report["observedCounts"]["total"], 0)
            self.assertTrue(report["excluded"][0]["reasons"])

    def test_calendar_window_is_half_open_and_clamps_month_end(self):
        self.assertEqual(str(METRIC.window_end(METRIC.day("2025-08-31"))), "2026-02-28")
        ledger = self.ledger()
        ledger["contributions"] = [self.entry("Before", mergedOn="2026-01-30"),
                                   self.entry("Start", mergedOn="2026-01-31"),
                                   self.entry("End", mergedOn="2026-07-31")]
        report = METRIC.analyze(ledger, "2026-08-01")
        self.assertEqual(report["windowStatus"], "complete")
        self.assertEqual(report["countedCapabilityIDs"], ["Start"])

    def test_as_of_does_not_include_future_merge_or_future_launch(self):
        ledger = self.ledger(); ledger["contributions"] = [self.entry(mergedOn="2026-03-01")]
        self.assertEqual(METRIC.analyze(ledger, "2026-02-01")["observedCounts"]["total"], 0)
        self.assertIsNone(METRIC.analyze(ledger, "2026-01-01")["observedCounts"])

    def test_duplicate_identity_cannot_inflate_count(self):
        ledger = self.ledger(); ledger["contributions"] = [self.entry(), self.entry()]
        with self.assertRaises(ValueError): METRIC.analyze(ledger, "2026-03-01")

    def test_missing_schema_dates_and_review_provenance_fail_closed(self):
        base = self.ledger(); base["contributions"] = [self.entry()]
        invalid = []
        for key, value in [("schemaVersion", True), ("repository", "other/repo"), ("contributions", {}),
                           ("reviewedThrough", "2027-01-01"), ("launch", {"date": "bad", "evidence": "https://example.com"})]:
            item = copy.deepcopy(base); item[key] = value; invalid.append(item)
        for key, value in [("mergedOn", "2026-02-30"), ("reviewed", "yes"), ("affiliation", "external"),
                           ("pullRequest", "https://github.com/other/repo/pull/1"), ("kind", "unknown")]:
            item = copy.deepcopy(base); item["contributions"][0][key] = value; invalid.append(item)
        item = copy.deepcopy(base); del item["launch"]; invalid.append(item)
        for ledger in invalid:
            with self.assertRaises(ValueError): METRIC.analyze(ledger, "2026-03-01")

    def test_empty_launched_ledger_is_only_zero_observed_not_a_census(self):
        report = METRIC.analyze(self.ledger(), "2026-03-01")
        self.assertEqual(report["observedCounts"]["total"], 0)
        self.assertFalse(report["censusVerified"])
        self.assertIsNone(report["reviewedThrough"])

    def test_cli_report_hash_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger = Path(folder) / "ledger.json"; ledger.write_text(json.dumps(self.ledger()))
            report = Path(folder) / "report.json"
            args = [str(ledger), "--as-of", "2026-03-01", "--output", str(report)]
            self.assertEqual(METRIC.main(args), 0)
            previous = report.read_bytes()
            self.assertEqual(len(json.loads(previous)["ledgerSHA256"]), 64)
            self.assertEqual(METRIC.main(args), 2)
            self.assertEqual(previous, report.read_bytes())
            self.assertEqual(METRIC.main([str(ledger), "--as-of", "bad"]), 2)
