"""Natural-language explanation of a parsed regular expression.

The explainer translates an AST into human-readable sentences.  It supports
Simplified Chinese (``zh``) and English (``en``) and is intentionally
hand-written (no machine translation) so the output reads like it was authored
by a native speaker.
"""

from __future__ import annotations

from typing import List

from .ast import (
    Alternate,
    Anchor,
    AnyChar,
    Backref,
    CharClass,
    Concat,
    Escape,
    Group,
    Literal,
    Node,
    ParseError,
    PredefinedClass,
    Repeat,
)
from .parser import parse

# Human-friendly names for predefined shorthands.
_CLASS_NAMES = {
    "d": ("digit (0-9)", "数字（0-9）"),
    "D": ("non-digit", "非数字"),
    "w": ("word character (letter, digit or underscore)", "单词字符（字母、数字或下划线）"),
    "W": ("non-word character", "非单词字符"),
    "s": ("whitespace", "空白字符"),
    "S": ("non-whitespace", "非空白字符"),
}

_GROUP_KIND = {
    "capture": ("capturing group", "捕获组"),
    "noncapture": ("non-capturing group", "非捕获组"),
    "named": ("named capturing group", "命名捕获组"),
    "lookahead": ("positive lookahead", "正向先行断言"),
    "neglookahead": ("negative lookahead", "负向先行断言"),
    "lookbehind": ("positive lookbehind", "正向后行断言"),
    "neglookbehind": ("negative lookbehind", "负向后行断言"),
    "atomic": ("atomic group", "原子组"),
}

_ANCHOR_NAMES = {
    "^": ("start of the string (or a line in multiline mode)", "字符串开头（多行模式下为行首）"),
    "$": ("end of the string (or a line in multiline mode)", "字符串结尾（多行模式下为行尾）"),
    "\\A": ("absolute start of the string", "字符串的绝对开头"),
    "\\Z": ("absolute end of the string", "字符串的绝对结尾"),
    "\\b": ("a word boundary", "单词边界"),
    "\\B": ("a non-word boundary", "非单词边界"),
}


class Explainer:
    def __init__(self, lang: str = "zh"):
        if lang not in ("zh", "en"):
            raise ValueError("lang must be 'zh' or 'en'")
        self.lang = lang

    def _t(self, en: str, zh: str) -> str:
        return zh if self.lang == "zh" else en

    # -- public ------------------------------------------------------------
    def explain(self, pattern: str) -> str:
        """Return a bullet-list explanation of *pattern*."""
        root = parse(pattern)
        lines: List[str] = []
        header = self._t("Pattern breakdown:", "正则解析：")
        lines.append(header)
        for sentence in self._explain_node(root, depth=0):
            lines.append(sentence)
        return "\n".join(lines)

    # -- node dispatch -----------------------------------------------------
    def _explain_node(self, node: Node, depth: int) -> List[str]:
        prefix = "  " * depth
        if isinstance(node, Concat):
            out: List[str] = []
            for part in node.parts:
                out.extend(self._explain_node(part, depth))
            return out
        if isinstance(node, Literal):
            shown = repr(node.value)
            return [f"{prefix}{self._t(f'Match the literal character {shown}', f'匹配字面字符 {shown}')}"]
        if isinstance(node, AnyChar):
            return [f"{prefix}{self._t('Match any character except a newline', '匹配除换行符以外的任意字符')}"]
        if isinstance(node, PredefinedClass):
            name = _CLASS_NAMES[node.symbol][0 if self.lang == "en" else 1]
            return [f"{prefix}{self._t(f'Match a {name}', f'匹配{name}')}"]
        if isinstance(node, Escape):
            if node.kind == "control":
                return [f"{prefix}{self._t(f'Match the control escape {node.value}', f'匹配控制转义 {node.value}')}"]
            if node.kind in ("hex", "unicode", "octal"):
                return [f"{prefix}{self._t(f'Match the character {node.value}', f'匹配字符 {node.value}')}"]
            return [f"{prefix}{self._t(f'Match {node.value!r}', f'匹配 {node.value!r}')}"]
        if isinstance(node, Anchor):
            name = _ANCHOR_NAMES[node.kind][0 if self.lang == "en" else 1]
            return [f"{prefix}{self._t(f'Assert {name}', f'断言{name}')}"]
        if isinstance(node, Backref):
            return [f"{prefix}{self._t(f'Match the same text captured by group {node.ref}', f'匹配第 {node.ref} 个捕获组/名为 {node.ref} 的组所捕获的相同文本')}"]
        if isinstance(node, CharClass):
            return [f"{prefix}{self._explain_charclass(node)}"]
        if isinstance(node, Group):
            en_kind, zh_kind = _GROUP_KIND[node.kind]
            kind = en_kind if self.lang == "en" else zh_kind
            if node.name:
                label = self._t(f'{kind} "{node.name}"', f'{kind}“{node.name}”')
            else:
                label = kind
            out = [f"{prefix}{self._t(f'Enter a {label}:', f'进入一个{label}：')}"]
            if node.body is not None:
                out.extend(self._explain_node(node.body, depth + 1))
            out.append(f"{prefix}{self._t('End of group.', '组结束。')}")
            return out
        if isinstance(node, Alternate):
            out = [self._t(f"{prefix}Match one of the following alternatives:",
                           f"{prefix}匹配以下任一分支：")]
            for idx, branch in enumerate(node.branches, 1):
                out.append(f"{prefix}  {self._t(f'Alternative {idx}:', f'分支 {idx}：')}")
                out.extend(self._explain_node(branch, depth + 2))
            return out
        if isinstance(node, Repeat):
            quant = self._quantifier_phrase(node)
            out = [f"{prefix}{self._t('Repeat the following', '重复以下内容')} {quant}:"]
            if node.body is not None:
                out.extend(self._explain_node(node.body, depth + 1))
            return out
        return [f"{prefix}{type(node).__name__}"]

    def _quantifier_phrase(self, node: Repeat) -> str:
        mn, mx = node.min_count, node.max_count
        greedy = node.greedy
        if self.lang == "zh":
            base = "任意次" if (mn == 0 and mx is None) else \
                   "至少一次" if (mn == 1 and mx is None) else \
                   "零次或一次" if (mn == 0 and mx == 1) else \
                   f"{mn} 到 {mx} 次" if mx is not None else \
                   f"至少 {mn} 次"
            if not greedy:
                base += "（懒惰匹配，尽可能少）"
            elif mx is None or (mx is not None and mx > mn):
                base += "（贪婪匹配，尽可能多）"
            return base
        base = "zero or more times" if (mn == 0 and mx is None) else \
               "one or more times" if (mn == 1 and mx is None) else \
               "zero or one time" if (mn == 0 and mx == 1) else \
               f"between {mn} and {mx} times" if mx is not None else \
               f"at least {mn} times"
        if not greedy:
            base += " (lazy, as few as possible)"
        elif mx is None or (mx is not None and mx > mn):
            base += " (greedy, as many as possible)"
        return base

    def _explain_charclass(self, node: CharClass) -> str:
        parts: List[str] = []
        for item in node.items:
            if item.kind == "char":
                parts.append(repr(item.value))
            elif item.kind == "range":
                a, _, b = item.value.partition("-")
                parts.append(self._t(f"{a!r} to {b!r}", f"{a!r} 到 {b!r}"))
            elif item.kind == "escape" and item.value.startswith("\\") \
                    and item.value[1] in _CLASS_NAMES:
                symbol = item.value[1]
                parts.append(_CLASS_NAMES[symbol][0 if self.lang == "en" else 1])
            else:
                parts.append(item.value)
        joined = ", ".join(parts)
        if self.lang == "zh":
            return f"匹配{'任一非' if node.negated else '任一'}字符类成员：{joined}"
        return f"Match {'any character NOT in' if node.negated else 'any character in'} the set: {joined}"


def explain(pattern: str, lang: str = "zh") -> str:
    """Convenience wrapper around :class:`Explainer`."""
    return Explainer(lang).explain(pattern)


__all__ = ["Explainer", "explain"]
