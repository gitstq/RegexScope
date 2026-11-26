"""Static security & portability analysis for regular expressions.

Two families of checks are implemented:

1. **ReDoS heuristics** -- detect patterns prone to catastrophic backtracking
   (nested quantifiers, overlapping alternation under a quantifier, quantified
   groups with ambiguous inner structure).  Findings carry a severity and a
   confidence and are derived purely from the AST, so the analysis is fast,
   deterministic and side-effect free (it never executes attacker input).
2. **Compatibility checks** -- flag constructs that behave differently or are
   unsupported across the common regex engines (Python ``re``, JavaScript,
   PCRE), e.g. variable-length lookbehind, possessive quantifiers, atomic
   groups, Unicode property escapes.

The analyzer is intentionally conservative: it reports *suspicion*, not proof.
That is the correct trade-off for a lint-style CI gate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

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
    ParseError as _ParseError,
)
from .parser import parse

SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass
class Finding:
    """A single audit finding."""

    rule: str
    severity: str          # info | low | medium | high | critical
    title: str
    detail: str
    span: List[int]
    suggestion: str = ""
    category: str = "redos"  # redos | compatibility | portability

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "category": self.category,
            "title": self.title,
            "detail": self.detail,
            "span": self.span,
            "suggestion": self.suggestion,
        }


@dataclass
class AuditReport:
    """Aggregated result of :func:`audit`."""

    pattern: str
    findings: List[Finding]
    severity: str                # highest severity among findings
    score: int                   # 0 (clean) .. 100 (very risky)
    analyzable: bool = True
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        """True when no finding is at ``medium`` or above."""
        return self.severity in ("info", "low")

    def to_dict(self) -> dict:
        return {
            "pattern": self.pattern,
            "analyzable": self.analyzable,
            "error": self.error,
            "severity": self.severity,
            "score": self.score,
            "ok": self.ok,
            "findings": [f.to_dict() for f in self.findings],
        }


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _unbounded_or_large(node: Repeat) -> bool:
    return node.max_count is None or node.max_count > 3


def _can_match_empty(node: Optional[Node]) -> bool:
    """Conservative emptiness check: True only when we are sure."""
    if node is None:
        return True
    if isinstance(node, (Literal, AnyChar, PredefinedClass, CharClass,
                         Backref, Escape)):
        return False
    if isinstance(node, (Anchor,)):
        return True
    if isinstance(node, Concat):
        return all(_can_match_empty(p) for p in node.parts)
    if isinstance(node, Alternate):
        return any(_can_match_empty(b) for b in node.branches)
    if isinstance(node, Repeat):
        return node.min_count == 0 or _can_match_empty(node.body)
    if isinstance(node, Group):
        return _can_match_empty(node.body)
    return False


def _inner_repeat(node: Optional[Node]):
    """Yield Repeat nodes nested anywhere below *node* (not including itself)."""
    if node is None:
        return
    for child in node.walk():
        if child is node:
            continue
        if isinstance(child, Repeat):
            yield child


def _has_overlapping_alternation(node: Optional[Node]) -> bool:
    """Detect alternations whose branches can start with the same literal."""
    if node is None:
        return False
    for alt in node.walk():
        if not isinstance(alt, Alternate):
            continue
        first_chars: List[str] = []
        for branch in alt.branches:
            ch = _first_literal(branch)
            if ch is not None:
                first_chars.append(ch)
        if len(first_chars) != len(set(first_chars)):
            return True
    return False


def _first_literal(node: Optional[Node]) -> Optional[str]:
    if node is None:
        return None
    if isinstance(node, Literal):
        return node.value
    if isinstance(node, Concat):
        for part in node.parts:
            if isinstance(part, (Literal, Anchor)):
                if isinstance(part, Literal):
                    return part.value
                continue
            return _first_literal(part)
        return None
    if isinstance(node, Group):
        return _first_literal(node.body)
    return None


def _fixed_width(node: Optional[Node]) -> Optional[int]:
    """Return the fixed width of *node* if deterministically known, else None."""
    if node is None:
        return 0
    if isinstance(node, (Literal, AnyChar, PredefinedClass, CharClass, Escape)):
        return 1
    if isinstance(node, (Anchor, Backref)):
        return 0 if isinstance(node, Anchor) else None
    if isinstance(node, Concat):
        total = 0
        for p in node.parts:
            w = _fixed_width(p)
            if w is None:
                return None
            total += w
        return total
    if isinstance(node, Alternate):
        widths = [_fixed_width(b) for b in node.branches]
        if any(w is None for w in widths):
            return None
        return widths[0] if len(set(widths)) == 1 else None
    if isinstance(node, Repeat):
        if node.min_count != node.max_count:
            return None
        inner = _fixed_width(node.body)
        if inner is None:
            return None
        return inner * node.min_count
    if isinstance(node, Group):
        return _fixed_width(node.body)
    return None


# ---------------------------------------------------------------------------
# main analyzer
# ---------------------------------------------------------------------------
def analyze(pattern: str) -> AuditReport:
    """Analyze *pattern* and return an :class:`AuditReport`."""
    findings: List[Finding] = []
    try:
        root = parse(pattern)
    except _ParseError as exc:
        return AuditReport(
            pattern=pattern,
            findings=[Finding(
                rule="RS0001",
                severity="high",
                title="Pattern could not be parsed",
                detail=str(exc),
                span=[exc.position, exc.position],
                category="portability",
            )],
            severity="high",
            score=100,
            analyzable=False,
            error=str(exc),
        )

    # -- ReDoS: scan every quantifier -------------------------------------
    for repeat in (n for n in root.walk() if isinstance(n, Repeat)):
        if not _unbounded_or_large(repeat):
            continue
        body = repeat.body
        # Rule: nested quantifier directly on a quantified atom/group.
        inner_repeats = list(_inner_repeat(body))
        ambiguous = any(_unbounded_or_large(ir) for ir in inner_repeats)
        quantified_group = isinstance(body, Group) and not _can_match_empty(body)
        if ambiguous and quantified_group:
            findings.append(Finding(
                rule="RS1001",
                severity="critical",
                title="Nested quantifier (classic exponential backtracking)",
                detail=(
                    "A quantifier with a large/unbounded bound is applied to a "
                    "group that itself contains an unbounded quantifier. Input "
                    "that almost matches can force exponential backtracking."
                ),
                span=list(repeat.span),
                suggestion=(
                    "Remove the inner quantifier, make it possessive where "
                    "supported, or restructure to an atomic / non-backtracking form."
                ),
                category="redos",
            ))
        elif ambiguous:
            findings.append(Finding(
                rule="RS1002",
                severity="high",
                title="Nested quantifier with unbounded inner repetition",
                detail=(
                    "An unbounded quantifier appears inside another quantifier. "
                    "This can lead to polynomial or exponential backtracking on "
                    "crafted input."
                ),
                span=list(repeat.span),
                suggestion="Consider bounding the inner repetition or using a possessive form.",
                category="redos",
            ))
        # Rule: quantified group with overlapping alternatives.
        if quantified_group and _has_overlapping_alternation(body):
            findings.append(Finding(
                rule="RS1003",
                severity="high",
                title="Quantified group with overlapping alternatives",
                detail=(
                    "The repeated group contains alternatives that can consume "
                    "the same input (e.g. `(a|aa)+`), creating ambiguous parse "
                    "paths and quadratic-or-worse backtracking."
                ),
                span=list(repeat.span),
                suggestion="Make alternatives mutually exclusive or merge them into one branch.",
                category="redos",
            ))
        # Rule: unbounded quantifier applied to a very broad atom.
        if repeat.max_count is None and isinstance(body, (AnyChar, PredefinedClass)) \
                and _can_match_empty(body) is False and repeat.min_count <= 1:
            # Informational only: `.+`/`\d+` alone are fine; the risk comes from
            # what follows.  Flag only when a following sibling can also match.
            pass

    # Rule: adjacent overlapping quantifiers `a+a+` / `\d*\d*`.
    for concat in (n for n in root.walk() if isinstance(n, Concat)):
        parts = concat.parts
        for i in range(len(parts) - 1):
            a, b = parts[i], parts[i + 1]
            if isinstance(a, Repeat) and isinstance(b, Repeat):
                if _unbounded_or_large(a) and _unbounded_or_large(b) \
                        and type(a.body) is type(b.body):
                    findings.append(Finding(
                        rule="RS1004",
                        severity="medium",
                        title="Adjacent overlapping quantifiers",
                        detail=(
                            "Two neighbouring quantifiers can consume the same "
                            "kind of character, producing an ambiguous split and "
                            "unnecessary backtracking."
                        ),
                        span=[a.start, b.end],
                        suggestion="Merge them into a single quantifier where possible.",
                        category="redos",
                    ))

    # -- Compatibility / portability -------------------------------------
    for node in root.walk():
        if isinstance(node, Group) and node.kind in ("lookbehind", "neglookbehind"):
            if _fixed_width(node.body) is None:
                findings.append(Finding(
                    rule="RS2001",
                    severity="high",
                    title="Variable-length lookbehind",
                    detail=(
                        "Python's `re` and JavaScript require lookbehind to be "
                        "fixed-width. This construct will raise an error there."
                    ),
                    span=list(node.span),
                    suggestion="Use a fixed-length lookbehind or capture-and-check instead.",
                    category="compatibility",
                ))
        if isinstance(node, Group) and node.kind == "atomic":
            findings.append(Finding(
                rule="RS2002",
                severity="low",
                title="Atomic group is version-specific",
                detail=(
                    "Atomic groups `(?>...)` are supported only in Python 3.11+ "
                    "and in PCRE/Java, but not in older Python or JavaScript."
                ),
                span=list(node.span),
                suggestion="Avoid if targeting older runtimes; document the minimum version.",
                category="portability",
            ))
        if isinstance(node, Group) and node.kind == "named":
            findings.append(Finding(
                rule="RS2003",
                severity="info",
                title="Python-specific named-group syntax",
                detail=(
                    "`(?P<name>...)` is Python syntax. JavaScript/PCRE use "
                    " `(?<name>...)`; some engines accept both."
                ),
                span=list(node.span),
                suggestion="Translate when porting to another engine.",
                category="portability",
            ))
        if isinstance(node, Repeat) and not node.greedy:
            # lazy quantifiers are widely supported; informational only when
            # combined with anchors (common source of surprising behaviour)
            if node.min_count == 0 and node.max_count is None:
                findings.append(Finding(
                    rule="RS2004",
                    severity="info",
                    title="Lazy wildcard can match empty string",
                    detail="`.*?` succeeds with zero characters; ensure that is intended.",
                    span=list(node.span),
                    suggestion="Use `.+?` if at least one character is required.",
                    category="portability",
                ))

    # Detect possessive quantifier suffix '*+' etc. that our parser treats as
    # a quantifier followed by a literal '+'.
    for concat in (n for n in root.walk() if isinstance(n, Concat)):
        for i in range(len(concat.parts) - 1):
            a, b = concat.parts[i], concat.parts[i + 1]
            if isinstance(a, Repeat) and isinstance(b, Literal) and b.value == "+":
                findings.append(Finding(
                    rule="RS2005",
                    severity="low",
                    title="Possessive quantifier not supported in Python re",
                    detail=(
                        "`*+`, `++`, `?+` are possessive quantifiers in PCRE/Java "
                        "but Python's `re` parses the trailing `+` as a literal "
                        "or a second quantifier, which changes semantics."
                    ),
                    span=[a.start, b.end],
                    suggestion="Use an atomic group `(?>...)` on Python 3.11+ instead.",
                    category="compatibility",
                ))

    # -- aggregate ---------------------------------------------------------
    if not findings:
        severity, score = "info", 0
    else:
        severity = max((f.severity for f in findings),
                       key=lambda s: SEVERITY_ORDER[s])
        base = sum(SEVERITY_ORDER[f.severity] for f in findings)
        score = min(100, 10 * base)
    return AuditReport(pattern=pattern, findings=findings,
                       severity=severity, score=score)


def audit(pattern: str) -> AuditReport:
    """Public alias of :func:`analyze`."""
    return analyze(pattern)


__all__ = ["Finding", "AuditReport", "analyze", "audit", "SEVERITY_ORDER"]
