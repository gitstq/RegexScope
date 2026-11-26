"""Tests for the ReDoS & compatibility auditor."""

import unittest

from regexscope.audit import SEVERITY_ORDER, audit


class TestAudit(unittest.TestCase):
    def test_clean_pattern(self):
        report = audit(r"\d{2,4}")
        self.assertTrue(report.ok)
        self.assertEqual(report.severity, "info")
        self.assertEqual(report.score, 0)

    def test_nested_quantifier_critical(self):
        report = audit(r"(a+)+$")
        self.assertFalse(report.ok)
        self.assertEqual(report.severity, "critical")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS1001", rules)

    def test_nested_quantifier_high(self):
        report = audit(r"(a+)*b")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS1001", rules)

    def test_overlapping_alternation(self):
        report = audit(r"(a|aa)+$")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS1003", rules)

    def test_variable_length_lookbehind(self):
        report = audit(r"(?<=a+)b")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS2001", rules)

    def test_fixed_length_lookbehind_clean(self):
        report = audit(r"(?<=ab)cd")
        rules = [f.rule for f in report.findings]
        self.assertNotIn("RS2001", rules)

    def test_atomic_group_flagged(self):
        report = audit(r"(?>a+)b")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS2002", rules)

    def test_named_group_info(self):
        report = audit(r"(?P<x>a)")
        rules = [f.rule for f in report.findings]
        self.assertIn("RS2003", rules)

    def test_parse_error_reported(self):
        report = audit("(")
        self.assertFalse(report.analyzable)
        self.assertEqual(report.severity, "high")
        self.assertIsNotNone(report.error)

    def test_severity_is_maximum(self):
        report = audit(r"(a+)+$")
        self.assertGreaterEqual(SEVERITY_ORDER[report.severity], 3)

    def test_to_dict(self):
        data = audit("a+").to_dict()
        self.assertIn("pattern", data)
        self.assertIn("findings", data)
        self.assertIn("score", data)

    def test_score_bounded(self):
        for pattern in [r"(a+)+$", r"(a|aa)+", r"a+b+", r"a{2,4}"]:
            report = audit(pattern)
            self.assertGreaterEqual(report.score, 0)
            self.assertLessEqual(report.score, 100)


if __name__ == "__main__":
    unittest.main()
