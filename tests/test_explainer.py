"""Tests for the natural-language explainer."""

import unittest

from regexscope.explainer import Explainer, explain


class TestExplainer(unittest.TestCase):
    def test_zh_literal(self):
        out = explain("abc", lang="zh")
        self.assertIn("正则解析", out)
        self.assertIn("字面字符", out)

    def test_en_literal(self):
        out = explain("abc", lang="en")
        self.assertIn("Pattern breakdown", out)
        self.assertIn("literal character", out)

    def test_quantifier_phrases(self):
        self.assertIn("任意次", explain("a*", lang="zh"))
        self.assertIn("至少一次", explain("a+", lang="zh"))
        self.assertIn("zero or more", explain("a*", lang="en"))
        self.assertIn("one or more", explain("a+", lang="en"))

    def test_class_and_anchor(self):
        out = explain(r"^\d+$", lang="zh")
        self.assertIn("数字", out)
        self.assertIn("字符串开头", out)

    def test_group_and_alternation(self):
        out = explain("(cat|dog)", lang="zh")
        self.assertIn("捕获组", out)
        self.assertIn("分支", out)

    def test_lookaround(self):
        out = explain(r"(?=ab)c", lang="zh")
        self.assertIn("先行断言", out)

    def test_named_group(self):
        out = explain(r"(?P<y>\d{4})", lang="zh")
        self.assertIn("year" if False else "命名捕获组", out)

    def test_invalid_lang(self):
        with self.assertRaises(ValueError):
            Explainer(lang="fr")

    def test_lazy_marker(self):
        out = explain("a+?", lang="en")
        self.assertIn("lazy", out)


if __name__ == "__main__":
    unittest.main()
