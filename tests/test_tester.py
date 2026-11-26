"""Tests for the declarative test-case runner."""

import json
import os
import tempfile
import unittest

from regexscope.tester import CaseResult, load_cases, run_case, run_cases


class TestTester(unittest.TestCase):
    def test_run_case_match(self):
        r = run_case({"pattern": r"\d+", "input": "abc123", "expect": "match"}, 0)
        self.assertTrue(r.passed)
        self.assertEqual(r.actual, "match")

    def test_run_case_no_match(self):
        r = run_case({"pattern": r"^x$", "input": "abc", "expect": "no-match"}, 0)
        self.assertTrue(r.passed)

    def test_run_case_group(self):
        r = run_case({"pattern": r"(\d+)", "input": "a123",
                      "expect": "group", "value": "123"}, 0)
        self.assertTrue(r.passed)
        self.assertEqual(r.actual, "'123'")

    def test_run_case_failure(self):
        r = run_case({"pattern": r"\d", "input": "abc", "expect": "match"}, 0)
        self.assertFalse(r.passed)

    def test_invalid_pattern(self):
        r = run_case({"pattern": "(", "input": "x", "expect": "match"}, 0)
        self.assertFalse(r.passed)
        self.assertEqual(r.actual, "compile-error")

    def test_run_cases_aggregate(self):
        cases = [
            {"pattern": r"\d+", "input": "123", "expect": "match"},
            {"pattern": r"\d+", "input": "abc", "expect": "no-match"},
        ]
        report = run_cases(cases)
        self.assertEqual(report.total, 2)
        self.assertEqual(report.passed, 2)
        self.assertTrue(report.ok)

    def test_load_json(self):
        cases = [{"pattern": "a", "input": "a", "expect": "match"}]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as fh:
            json.dump(cases, fh)
            path = fh.name
        try:
            self.assertEqual(len(load_cases(path)), 1)
        finally:
            os.unlink(path)

    def test_load_jsonl(self):
        lines = [
            '{"pattern": "a", "input": "a", "expect": "match"}',
            '{"pattern": "b", "input": "a", "expect": "no-match"}',
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False,
                                         encoding="utf-8") as fh:
            fh.write("\n".join(lines))
            path = fh.name
        try:
            self.assertEqual(len(load_cases(path)), 2)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
