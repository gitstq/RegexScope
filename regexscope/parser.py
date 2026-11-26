"""A hand-written recursive-descent parser for Python-flavoured regexes.

Design goals
------------
* **Zero dependency** -- it deliberately does not use ``re``, ``sre_parse`` or
  ``re._parser``.  Those are private CPython modules whose layout changes
  between releases; a self-contained parser keeps RegexScope deterministic and
  portable across Python 3.8+.
* **Faithful spans** -- every node records ``[start, end)`` offsets so a
  finding can be mapped back onto the source pattern.
* **Graceful error reporting** -- malformed input raises :class:`ParseError`
  with a human-readable message and an exact offset.

Grammar (informal)
------------------
::

    alternate := concat ( '|' concat )*
    concat    := repeat*
    repeat    := atom quantifier?
    quantifier:= ( '*' | '+' | '?' | '{m}' | '{m,}' | '{m,n}' ) '?'?
    atom      := group | charclass | escape | anchor | '.' | literal
    group     := '(' ( '?:' | '?P<name>' | '?=' | '?!' | '?<=' | '?<!' | '?>' )? alternate ')'
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from .ast import (
    Alternate,
    Anchor,
    AnyChar,
    Backref,
    CharClass,
    CharClassItem,
    Concat,
    Escape,
    Group,
    Literal,
    Node,
    ParseError,
    PredefinedClass,
    Repeat,
)

# Characters that carry special meaning outside a character class.
_META = set(".^$*+?{}[]|()\\")

# Escapes that represent a control character.
_CONTROL_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    "f": "\f",
    "v": "\v",
    "a": "\a",
    "b": "\b",  # inside a class, \b means backspace; handled there
}

# Named predefined classes.
_PREDEFINED = set("dDwWsS")


class _Parser:
    def __init__(self, pattern: str):
        self.pattern = pattern
        self.pos = 0
        self.n = len(pattern)

    # -- low level helpers -------------------------------------------------
    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        return self.pattern[idx] if idx < self.n else ""

    def _at_end(self) -> bool:
        return self.pos >= self.n

    def _error(self, message: str, position: Optional[int] = None) -> None:
        raise ParseError(message, self.pos if position is None else position)

    # -- entry point -------------------------------------------------------
    def parse(self) -> Node:
        if self.n == 0:
            return Concat(start=0, end=0)
        node = self._parse_alternate()
        if not self._at_end():
            # Unbalanced ')'
            if self._peek() == ")":
                self._error("unbalanced closing parenthesis")
            self._error(f"unexpected character {self._peek()!r}")
        return node

    # -- grammar rules -----------------------------------------------------
    def _parse_alternate(self) -> Node:
        branches: List[Node] = [self._parse_concat()]
        while self._peek() == "|":
            bar = self.pos
            self.pos += 1
            branches.append(self._parse_concat())
        if len(branches) == 1:
            return branches[0]
        return Alternate(branches=branches,
                         start=branches[0].start,
                         end=branches[-1].end)

    def _parse_concat(self) -> Node:
        parts: List[Node] = []
        while not self._at_end() and self._peek() not in "|)":
            parts.append(self._parse_repeat())
        if not parts:
            # Empty branch, e.g. "a|" or "(|a)".
            return Concat(start=self.pos, end=self.pos)
        if len(parts) == 1:
            return parts[0]
        return Concat(parts=parts, start=parts[0].start, end=parts[-1].end)

    def _parse_repeat(self) -> Node:
        atom = self._parse_atom()
        if self._at_end():
            return atom
        ch = self._peek()
        quant_start = self.pos
        min_count: Optional[int] = None
        max_count: Optional[int] = None
        consumed = False
        if ch == "*":
            min_count, max_count = 0, None
            self.pos += 1
            consumed = True
        elif ch == "+":
            min_count, max_count = 1, None
            self.pos += 1
            consumed = True
        elif ch == "?":
            min_count, max_count = 0, 1
            self.pos += 1
            consumed = True
        elif ch == "{":
            parsed = self._try_parse_braces()
            if parsed is not None:
                min_count, max_count = parsed
                consumed = True
        if not consumed:
            return atom
        # Possessive / atomic quantifier suffix '*+' is not a Python construct;
        # leave it to the auditor to flag rather than swallowing it here.
        greedy = True
        if self._peek() == "?":
            greedy = False
            self.pos += 1
        return Repeat(body=atom,
                      min_count=int(min_count),
                      max_count=max_count,
                      greedy=greedy,
                      start=atom.start,
                      end=self.pos)

    def _try_parse_braces(self) -> Optional[Tuple[int, Optional[int]]]:
        """Try to parse ``{m}``/``{m,}``/``{m,n}``.  Returns None if the
        construct is not a well-formed quantifier (then ``{`` is a literal)."""
        save = self.pos
        i = self.pos + 1
        s = self.pattern
        # read first integer
        digits1 = ""
        while i < self.n and s[i].isdigit():
            digits1 += s[i]
            i += 1
        if not digits1:
            self.pos = save
            return None
        if i < self.n and s[i] == "}":
            self.pos = i + 1
            m = int(digits1)
            return (m, m)
        if i >= self.n or s[i] != ",":
            self.pos = save
            return None
        i += 1
        digits2 = ""
        while i < self.n and s[i].isdigit():
            digits2 += s[i]
            i += 1
        if i >= self.n or s[i] != "}":
            self.pos = save
            return None
        m = int(digits1)
        mx = int(digits2) if digits2 else None
        if mx is not None and mx < m:
            self._error("min repeat greater than max repeat", i)
        self.pos = i + 1
        return (m, mx)

    def _parse_atom(self) -> Node:
        start = self.pos
        ch = self._peek()
        if ch == "(":
            return self._parse_group()
        if ch == "[":
            return self._parse_charclass()
        if ch == "\\":
            return self._parse_escape(in_class=False)
        if ch == ".":
            self.pos += 1
            return AnyChar(start=start, end=self.pos)
        if ch == "^":
            self.pos += 1
            return Anchor(kind="^", start=start, end=self.pos)
        if ch == "$":
            self.pos += 1
            return Anchor(kind="$", start=start, end=self.pos)
        if ch in "*+?":
            self._error(f"nothing to repeat before {ch!r}")
        # literal
        self.pos += 1
        return Literal(value=ch, start=start, end=self.pos)

    def _parse_group(self) -> Node:
        start = self.pos
        self.pos += 1  # consume '('
        kind = "capture"
        name: Optional[str] = None
        if self._peek() == "?":
            self.pos += 1
            nxt = self._peek()
            if nxt == ":":
                kind = "noncapture"
                self.pos += 1
            elif nxt == "P":
                # (?P<name>...) or (?P=name)
                if self._peek(1) == "=":
                    self.pos += 2
                    ref = self._read_until(")")
                    return Backref(ref=ref, start=start, end=self.pos)
                if self._peek(1) != "<":
                    self._error("malformed named group")
                self.pos += 2
                name = self._read_until(">")
                if not name:
                    self._error("empty group name")
                kind = "named"
            elif nxt == "=":
                kind = "lookahead"
                self.pos += 1
            elif nxt == "!":
                kind = "neglookahead"
                self.pos += 1
            elif nxt == "<":
                if self._peek(1) == "=":
                    kind = "lookbehind"
                    self.pos += 2
                elif self._peek(1) == "!":
                    kind = "neglookbehind"
                    self.pos += 2
                else:
                    self._error("unknown group extension")
            elif nxt == ">":
                kind = "atomic"
                self.pos += 1
            else:
                self._error("unknown group extension")
        body = self._parse_alternate()
        if self._peek() != ")":
            self._error("missing closing parenthesis")
        self.pos += 1
        return Group(body=body, kind=kind, name=name,
                     start=start, end=self.pos)

    def _read_until(self, terminator: str) -> str:
        out: List[str] = []
        while not self._at_end() and self._peek() != terminator:
            out.append(self._peek())
            self.pos += 1
        if self._at_end():
            self._error(f"expected {terminator!r}")
        self.pos += 1  # consume terminator
        return "".join(out)

    def _parse_charclass(self) -> Node:
        start = self.pos
        self.pos += 1  # consume '['
        negated = False
        if self._peek() == "^":
            negated = True
            self.pos += 1
        items: List[CharClassItem] = []
        first = True
        while not self._at_end():
            if self._peek() == "]" and not first:
                self.pos += 1
                return CharClass(negated=negated, items=items,
                                 start=start, end=self.pos)
            first = False
            item_start = self.pos
            if self._peek() == "\\":
                # escape inside class
                esc = self._parse_escape(in_class=True, as_item=True)
                assert isinstance(esc, CharClassItem)
                items.append(esc)
                continue
            ch = self._peek()
            self.pos += 1
            # range detection: ch '-' next, but not trailing '-'
            if self._peek() == "-" and self._peek(1) not in ("", "]"):
                self.pos += 1  # consume '-'
                if self._peek() == "\\":
                    right = self._parse_escape(in_class=True, as_item=True)
                    right_val = right.value if right.kind == "char" else right.value
                else:
                    right_val = self._peek()
                    self.pos += 1
                items.append(CharClassItem(
                    kind="range",
                    value=f"{ch}-{right_val}",
                    start=item_start,
                    end=self.pos,
                ))
            else:
                items.append(CharClassItem(
                    kind="char", value=ch, start=item_start, end=self.pos))
        self._error("unterminated character class", start)

    def _parse_escape(self, in_class: bool, as_item: bool = False) -> Node:
        start = self.pos
        self.pos += 1  # consume backslash
        if self._at_end():
            self._error("trailing backslash", start)
        ch = self._peek()
        self.pos += 1

        if ch in _PREDEFINED:
            if in_class and as_item:
                return CharClassItem(kind="escape", value=f"\\{ch}",
                                     start=start, end=self.pos)
            return PredefinedClass(symbol=ch, start=start, end=self.pos)
        if ch in _CONTROL_ESCAPES:
            value = "\\" + ch
            if in_class and as_item:
                return CharClassItem(kind="escape", value=value,
                                     start=start, end=self.pos)
            return Escape(kind="control", value=value,
                          start=start, end=self.pos)
        if ch == "b" and not in_class:
            return Anchor(kind="\\b", start=start, end=self.pos)
        if ch == "B" and not in_class:
            return Anchor(kind="\\B", start=start, end=self.pos)
        if ch == "A" and not in_class:
            return Anchor(kind="\\A", start=start, end=self.pos)
        if ch == "Z" and not in_class:
            return Anchor(kind="\\Z", start=start, end=self.pos)
        if ch in "uU":
            width = 4 if ch == "u" else 8
            digits = ""
            for _ in range(width):
                if self._at_end() or self._peek() not in "0123456789abcdefABCDEF":
                    self._error("incomplete unicode escape", start)
                digits += self._peek()
                self.pos += 1
            value = "\\" + ch + digits
            if in_class and as_item:
                return CharClassItem(kind="escape", value=value,
                                     start=start, end=self.pos)
            return Escape(kind="unicode", value=value,
                          start=start, end=self.pos)
        if ch == "x":
            digits = ""
            for _ in range(2):
                if self._at_end() or self._peek() not in "0123456789abcdefABCDEF":
                    self._error("incomplete hex escape", start)
                digits += self._peek()
                self.pos += 1
            value = "\\x" + digits
            if in_class and as_item:
                return CharClassItem(kind="escape", value=value,
                                     start=start, end=self.pos)
            return Escape(kind="hex", value=value,
                          start=start, end=self.pos)
        if ch.isdigit():
            # numeric back-reference
            ref = ch
            while not self._at_end() and self._peek().isdigit():
                ref += self._peek()
                self.pos += 1
            return Backref(ref=ref, start=start, end=self.pos)
        # Escaped metacharacter or ordinary char -> literal.
        value = ch
        if in_class and as_item:
            if ch == "b":
                value = "\\b"  # backspace inside class
            return CharClassItem(kind="escape", value=value,
                                 start=start, end=self.pos)
        return Literal(value=value, start=start, end=self.pos)


def parse(pattern: str) -> Node:
    """Parse *pattern* into an AST.

    Args:
        pattern: The regular-expression source string.

    Returns:
        The root :class:`~regexscope.ast.Node` (usually a ``Concat`` or
        ``Alternate``).

    Raises:
        :class:`~regexscope.ast.ParseError`: on malformed input.
    """
    return _Parser(pattern).parse()


def to_dict(node: Node) -> dict:
    """Convert an AST into a JSON-serialisable dictionary."""
    base = {"type": type(node).__name__, "span": list(node.span)}
    if isinstance(node, Literal):
        base["value"] = node.value
    elif isinstance(node, AnyChar):
        pass
    elif isinstance(node, PredefinedClass):
        base["symbol"] = node.symbol
    elif isinstance(node, Escape):
        base.update(kind=node.kind, value=node.value)
    elif isinstance(node, Anchor):
        base["kind"] = node.kind
    elif isinstance(node, Backref):
        base["ref"] = node.ref
    elif isinstance(node, CharClass):
        base["negated"] = node.negated
        base["items"] = [{"kind": i.kind, "value": i.value}
                         for i in node.items]
    elif isinstance(node, Group):
        base["kind"] = node.kind
        if node.name:
            base["name"] = node.name
        base["body"] = to_dict(node.body) if node.body else None
    elif isinstance(node, Concat):
        base["parts"] = [to_dict(p) for p in node.parts]
    elif isinstance(node, Alternate):
        base["branches"] = [to_dict(b) for b in node.branches]
    elif isinstance(node, Repeat):
        base.update(
            min=node.min_count,
            max=node.max_count,
            greedy=node.greedy,
            body=to_dict(node.body) if node.body else None,
        )
    return base


__all__ = ["parse", "to_dict"]
