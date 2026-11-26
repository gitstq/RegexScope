"""AST node definitions for the RegexScope regular-expression parser.

Every node is a plain, immutable-by-convention dataclass carrying a source
span (``start``/``end``) so downstream tools (explainer, auditor, reporter)
can point back to the exact fragment of the pattern a finding refers to.

The module intentionally depends only on the Python standard library and
defines no behaviour beyond data holding -- parsing lives in :mod:`parser`,
interpretation in :mod:`explainer`, analysis in :mod:`audit`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class Node:
    """Base class for all AST nodes.

    Attributes:
        start: Inclusive start offset in the original pattern string.
        end: Exclusive end offset in the original pattern string.
    """

    start: int = 0
    end: int = 0

    @property
    def span(self) -> Tuple[int, int]:
        return (self.start, self.end)

    def children(self) -> List["Node"]:
        """Return the direct child nodes (default: none)."""
        return []

    def walk(self):
        """Yield this node and all descendants in depth-first order."""
        yield self
        for child in self.children():
            yield from child.walk()


@dataclass
class Literal(Node):
    """A single literal character, e.g. ``a`` or an escaped ``\\.``."""

    value: str = ""


@dataclass
class AnyChar(Node):
    """The dot metacharacter ``.``."""


@dataclass
class CharClassItem:
    """One item inside a character class.

    ``kind`` is one of ``"char"``, ``"range"``, ``"escape"``.  For ``range``
    ``value`` holds ``"a-z"``; for ``escape`` it holds e.g. ``"\\d"``.
    """

    kind: str
    value: str
    start: int = 0
    end: int = 0


@dataclass
class CharClass(Node):
    """A bracket expression ``[...]``.

    Attributes:
        negated: True for ``[^...]``.
        items: The list of characters / ranges / class escapes.
    """

    negated: bool = False
    items: List[CharClassItem] = field(default_factory=list)


@dataclass
class PredefinedClass(Node):
    """A predefined shorthand such as ``\\d``, ``\\w``, ``\\s`` (or negated)."""

    symbol: str = ""  # one of d D w W s S

    @property
    def negated(self) -> bool:
        return self.symbol.isupper()


@dataclass
class Escape(Node):
    """A control/hex escape or an escaped metacharacter.

    ``kind`` is one of ``"control"`` (\\n \\t ...), ``"hex"`` (\\xHH),
    ``"unicode"`` (\\uHHHH / \\UHHHHHHHH), ``"octal"`` or ``"literal"``.
    """

    kind: str = "literal"
    value: str = ""


@dataclass
class Anchor(Node):
    """A zero-width assertion.

    ``kind`` is one of ``^ $ \\A \\Z \\b \\B``.
    """

    kind: str = ""


@dataclass
class Backref(Node):
    """A numeric or named back-reference (``\\1`` / ``(?P=name)``)."""

    ref: str = ""


@dataclass
class Group(Node):
    """A parenthesised sub-expression.

    ``kind`` is one of:
    ``capture``, ``noncapture``, ``named``, ``lookahead``, ``neglookahead``,
    ``lookbehind``, ``neglookbehind``, ``atomic``.
    """

    body: Optional[Node] = None
    kind: str = "capture"
    name: Optional[str] = None

    def children(self) -> List[Node]:
        return [self.body] if self.body is not None else []


@dataclass
class Concat(Node):
    """An ordered sequence of nodes that must match consecutively."""

    parts: List[Node] = field(default_factory=list)

    def children(self) -> List[Node]:
        return list(self.parts)


@dataclass
class Alternate(Node):
    """A set of alternative branches (``a|b|c``)."""

    branches: List[Node] = field(default_factory=list)

    def children(self) -> List[Node]:
        return list(self.branches)


@dataclass
class Repeat(Node):
    """A quantified node (``* + ? {m,n}``).

    Attributes:
        min_count: Minimum repetitions.
        max_count: Maximum repetitions, ``None`` means unbounded.
        greedy: False for lazy quantifiers (``*?`` etc.).
    """

    body: Optional[Node] = None
    min_count: int = 0
    max_count: Optional[int] = None
    greedy: bool = True

    def children(self) -> List[Node]:
        return [self.body] if self.body is not None else []


@dataclass
class ParseError(Exception):
    """Raised when the parser cannot make sense of the input pattern."""

    message: str = ""
    position: int = 0

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.message} at position {self.position}"


__all__ = [
    "Node",
    "Literal",
    "AnyChar",
    "CharClassItem",
    "CharClass",
    "PredefinedClass",
    "Escape",
    "Anchor",
    "Backref",
    "Group",
    "Concat",
    "Alternate",
    "Repeat",
    "ParseError",
]
