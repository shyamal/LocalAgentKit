"""Reviewed M14 ledger fixtures; no actual issue inventory or telemetry."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("signals", Path(__file__).parents[1] / "issue_signals.py")
SIGNALS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SIGNALS)
ROOT = Path(__file__).resolve().parents[2]


class IssueSignalTests(unittest.TestCase):
    def ledger(self, *entries):
        return {"schemaVersion": 1, "repository": "shyamal/LocalAgentKit",
                "reviewedThrough": None, "threads": list(entries)}

    def entry(self, number=1, **changes):
        return {"source": f"https://github.com/shyamal/LocalAgentKit/issues/{number}",
                "createdOn": "2026-12-02", "reviewedOn": "2026-12-03", "state": "open",
                "categories": ["guardrail-refusal"], "duplicateOf": None, **changes}

    def report(self, ledger):
        return SIGNALS.analyze(ledger, "2026-12-01", "2027-01-01")

    def test_actual_empty_ledger_cannot_claim_zero_population_volume(self):
        data = json.loads((ROOT / "docs/adoption/issue-signals.json").read_text())
        report = self.report(data)
        self.assertEqual(report["observedThreadCount"], 0)
        self.assertEqual(report["reviewCoverage"], "unrecorded")
        self.assertIsNone(report["populationVolume"])
        self.assertFalse(report["censusVerified"])

    def test_overlapping_categories_count_one_thread(self):
        report = self.report(self.ledger(self.entry(categories=list(SIGNALS.CATEGORIES))))
        self.assertEqual(report["observedThreadCount"], 1)
        self.assertEqual(report["observedCategoryCounts"], {"guardrail-refusal": 1, "context-limit": 1})

    def test_duplicates_remain_in_raw_volume_but_not_nonduplicate_counts(self):
        root = self.entry()
        duplicate = self.entry(2, duplicateOf=root["source"])
        report = self.report(self.ledger(root, duplicate))
        self.assertEqual(report["observedThreadCount"], 2)
        self.assertEqual(report["observedCategoryCounts"]["guardrail-refusal"], 2)
        self.assertEqual(report["nonDuplicateCategoryCounts"]["guardrail-refusal"], 1)

    def test_pending_other_and_closed_threads_have_distinct_semantics(self):
        report = self.report(self.ledger(self.entry(reviewedOn=None), self.entry(2, categories=[]),
                                         self.entry(3, state="closed")))
        self.assertEqual(report["pendingReviewCount"], 1)
        self.assertEqual(report["observedThreadCount"], 1)
        self.assertEqual(report["currentRecordedStates"]["closed"], 1)
        self.assertEqual(len(report["excluded"]), 2)

    def test_window_uses_creation_date_and_exclusive_end(self):
        report = self.report(self.ledger(self.entry(createdOn="2026-11-30"),
                                         self.entry(2, createdOn="2026-12-01"),
                                         self.entry(3, createdOn="2027-01-01", reviewedOn="2027-01-02")))
        self.assertEqual(report["countedSources"], ["https://github.com/shyamal/LocalAgentKit/issues/2"])

    def test_duplicate_sources_dangling_parents_and_cycles_fail(self):
        root = self.entry()
        samples = [self.ledger(root, root), self.ledger(self.entry(duplicateOf="https://github.com/shyamal/LocalAgentKit/issues/99")),
                   self.ledger(self.entry(duplicateOf=root["source"]))]
        for sample in samples:
            with self.assertRaises(ValueError): self.report(sample)

    def test_invalid_evidence_does_not_produce_counts(self):
        for changes in [{"createdOn": "2026-02-30"}, {"reviewedOn": "2026-01-01"},
                        {"categories": ["context-limit", "context-limit"]}, {"categories": ["other"]},
                        {"state": "resolved"}, {"source": "https://github.com/other/repo/issues/1"}]:
            with self.assertRaises(ValueError): self.report(self.ledger(self.entry(**changes)))
        for key, value in [("schemaVersion", True), ("repository", "other"), ("threads", {}), ("reviewedThrough", "bad")]:
            ledger = self.ledger(); ledger[key] = value
            with self.assertRaises(ValueError): self.report(ledger)
        for start, end in [("2026-12-01", "2026-12-01"), ("bad", "2027-01-01")]:
            with self.assertRaises(ValueError): SIGNALS.analyze(self.ledger(), start, end)

    def test_discussions_and_declared_review_cutoff_remain_observations(self):
        entry = self.entry(source="https://github.com/shyamal/LocalAgentKit/discussions/1")
        ledger = self.ledger(entry); ledger["reviewedThrough"] = "2026-12-10"
        report = self.report(ledger)
        self.assertEqual(report["observedThreadCount"], 1)
        self.assertFalse(report["censusVerified"])
        self.assertIn("not verified", report["reviewCoverage"])

    def test_cli_hash_and_fresh_output(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger = Path(folder) / "ledger.json"; ledger.write_text(json.dumps(self.ledger()))
            output = Path(folder) / "report.json"
            args = [str(ledger), "--since", "2026-12-01", "--until", "2027-01-01", "--output", str(output)]
            self.assertEqual(SIGNALS.main(args), 0)
            previous = output.read_bytes()
            self.assertEqual(len(json.loads(previous)["ledgerSHA256"]), 64)
            self.assertEqual(SIGNALS.main(args), 2)
            self.assertEqual(previous, output.read_bytes())
