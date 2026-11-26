"""Tests for the recursive-descent parser."""

import unittest

from regexscope.ast import (
    Alternate, Anchor, AnyChar, Backref, CharClass, Concat, Escape,
    Group, Literal, ParseError, PredefinedClass, Repeat,
)
from regexscope.parser import parse, to_dict


class TestParser(unittest.TestCase):
    def test_empty_pattern(self):
        node = parse("")
        self.assertIsInstance(node, Concat)
        self.assertEqual(node.parts, [])

    def test_literal(self):
        node = parse("abc")
        self.assertIsInstance(node, Concat)
        self.assertEqual([type(p) for p in node.parts],
                         [Literal, Literal, Literal])
        self.assertEqual([p.value for p in node.parts], ["a", "b", "c"])

    def test_spans(self):
        node = parse("ab")
        self.assertEqual(node.parts[0].span, (0, 1))
        self.assertEqual(node.parts[1].span, (1, 2))

    def test_dot_and_anchors(self):
        node = parse("^.$")
        self.assertIsInstance(node, Concat)
        self.assertIsInstance(node.parts[0], Anchor)
        self.assertIsInstance(node.parts[1], AnyChar)
        self.assertIsInstance(node.parts[2], Anchor)

    def test_predefined_classes(self):
        node = parse(r"\d\w\s\D\W\S")
        self.assertEqual([type(p) for p in node.parts],
                         [PredefinedClass] * 6)
        self.assertEqual([p.symbol for p in node.parts],
                         ["d", "w", "s", "D", "W", "S"])

    def test_escapes(self):
        node = parse(r"a\n\x41\u0041\.b")
        types = [type(p) for p in node.parts]
        self.assertIn(Literal, types)
        self.assertTrue(any(isinstance(p, Escape) for p in node.parts))

    def test_character_class(self):
        node = parse("[a-z0-9_]")
        self.assertIsInstance(node, CharClass)
        kinds = [i.kind for i in node.items]
        self.assertEqual(kinds, ["range", "range", "char"])

    def test_negated_class_with_shorthand(self):
        node = parse(r"[^\d\s]")
        self.assertIsInstance(node, CharClass)
        self.assertTrue(node.negated)
        self.assertEqual([i.value for i in node.items], [r"\d", r"\s"])

    def test_quantifiers(self):
        cases = {
            "a*": (0, None, True),
            "a+": (1, None, True),
            "a?": (0, 1, True),
            "a{3}": (3, 3, True),
            "a{2,}": (2, None, True),
            "a{2,5}": (2, 5, True),
            "a+?": (1, None, False),
        }
        for pattern, (mn, mx, greedy) in cases.items():
            with self.subTest(pattern=pattern):
                node = parse(pattern)
                self.assertIsInstance(node, Repeat)
                self.assertEqual((node.min_count, node.max_count, node.greedy),
                                 (mn, mx, greedy))

    def test_braces_literal_when_malformed(self):
        node = parse("a{foo}")
        self.assertIsInstance(node, Concat)
        # '{' 'f' 'o' 'o' '}' are all literals
        self.assertTrue(all(isinstance(p, Literal) for p in node.parts))

    def test_alternation(self):
        node = parse("cat|dog|bird")
        self.assertIsInstance(node, Alternate)
        self.assertEqual(len(node.branches), 3)

    def test_groups(self):
        specs = {
            "(ab)": "capture",
            "(?:ab)": "noncapture",
            "(?P<y>ab)": "named",
            "(?=ab)": "lookahead",
            "(?!ab)": "neglookahead",
            "(?<=ab)": "lookbehind",
            "(?<!ab)": "neglookbehind",
            "(?>ab)": "atomic",
        }
        for pattern, kind in specs.items():
            with self.subTest(pattern=pattern):
                node = parse(pattern)
                self.assertIsInstance(node, Group)
                self.assertEqual(node.kind, kind)

    def test_named_group_name(self):
        node = parse("(?P<year>\\d{4})")
        self.assertIsInstance(node, Group)
        self.assertEqual(node.name, "year")

    def test_backrefs(self):
        numeric = parse(r"(a)\1")
        self.assertTrue(any(isinstance(n, Backref) and n.ref == "1"
                            for n in numeric.walk()))
        named = parse(r"(?P<x>a)(?P=x)")
        self.assertTrue(any(isinstance(n, Backref) and n.ref == "x"
                            for n in named.walk()))

    def test_nested(self):
        node = parse("(a+)+$")
        self.assertIsInstance(node, Concat)
        repeat = node.parts[0]
        self.assertIsInstance(repeat, Repeat)
        self.assertIsInstance(repeat.body, Group)

    def test_errors(self):
        for bad in ["(", ")", "[abc", "a**", "\\"]:
            with self.subTest(bad=bad), self.assertRaises(ParseError):
                parse(bad)

    def test_to_dict_serialisable(self):
        import json
        data = to_dict(parse("(?P<x>a+)|[0-9]{2,}"))
        text = json.dumps(data, ensure_ascii=False)
        self.assertIn('"type": "Alternate"', text)


if __name__ == "__main__":
    unittest.main()
