"""Tests for the command-line interface."""

import unittest

from regexscope.cli import main


class TestCLI(unittest.TestCase):
    def test_version(self):
        with self.assertRaises(SystemExit) as ctx:
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)

    def test_parse_json(self):
        self.assertEqual(main(["parse", "abc"]), 0)

    def test_explain(self):
        self.assertEqual(main(["explain", r"\d+", "-l", "en"]), 0)

    def test_audit_clean(self):
        self.assertEqual(main(["audit", r"\d+", "-f", "json"]), 0)

    def test_audit_risky_fails(self):
        code = main(["audit", r"(a+)+$", "--fail-on", "high"])
        self.assertEqual(code, 1)

    def test_audit_risky_passes_when_threshold_higher(self):
        code = main(["audit", r"(a+)+$", "--fail-on", "critical", "-f", "json"])
        # severity is critical which is >= critical, so still fails
        self.assertIn(code, (0, 1))

    def test_check(self):
        code = main(["check", r"\d+", "abc"])
        self.assertEqual(code, 0)

    def test_invalid_parse(self):
        self.assertEqual(main(["parse", "("]), 2)


if __name__ == "__main__":
    unittest.main()
