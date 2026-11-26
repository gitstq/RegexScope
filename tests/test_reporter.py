"""Tests for output renderers."""

import json
import unittest

from regexscope.audit import audit
from regexscope.reporter import (
    render, render_json, render_markdown, render_sarif, render_text,
)


class TestReporter(unittest.TestCase):
    def setUp(self):
        self.risky = audit(r"(a+)+$")
        self.clean = audit(r"\d+")

    def test_text(self):
        text = render_text(self.risky)
        self.assertIn("RegexScope audit", text)
        self.assertIn("critical", text.lower())

    def test_text_clean(self):
        text = render_text(self.clean)
        self.assertIn("No issues", text)

    def test_json(self):
        data = json.loads(render_json(self.risky))
        self.assertEqual(data["pattern"], r"(a+)+$")
        self.assertIsInstance(data["findings"], list)

    def test_markdown(self):
        md = render_markdown(self.risky)
        self.assertIn("# RegexScope Audit Report", md)
        self.assertIn("| Rule |", md)

    def test_sarif(self):
        doc = json.loads(render_sarif(self.risky))
        self.assertEqual(doc["version"], "2.1.0")
        self.assertIn("runs", doc)
        self.assertGreater(len(doc["runs"][0]["results"]), 0)

    def test_render_dispatch(self):
        for fmt in ["text", "json", "markdown", "sarif"]:
            with self.subTest(fmt=fmt):
                self.assertTrue(render(self.risky, fmt))

    def test_unknown_format(self):
        with self.assertRaises(ValueError):
            render(self.risky, "yaml")


if __name__ == "__main__":
    unittest.main()
