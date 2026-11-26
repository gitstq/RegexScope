"""RegexScope -- zero-dependency regular-expression analysis toolkit.

RegexScope parses a Python-flavoured regular expression into an AST using a
hand-written recursive-descent parser (no ``re._parser`` dependency), explains
it in natural language, audits it for ReDoS and cross-engine portability
issues, and verifies behaviour with declarative test cases.

Quick start::

    from regexscope import parse, explain, audit, to_dict

    tree = parse(r"(a+)+$")
    print(explain(r"\\d+", lang="zh"))
    report = audit(r"(a+)+$")
    print(report.severity, report.score)

The package has no third-party runtime dependencies and supports Python 3.8+.
"""

from .ast import (
    Alternate, Anchor, AnyChar, Backref, CharClass, Concat, Escape, Group,
    Literal, Node, ParseError, PredefinedClass, Repeat,
)
from .parser import parse, to_dict
from .explainer import Explainer, explain
from .audit import AuditReport, Finding, analyze, audit
from .reporter import render
from .tester import TestReport, load_cases, run_cases
from .version import __version__

__all__ = [
    "__version__",
    "parse", "to_dict", "explain", "Explainer",
    "audit", "analyze", "AuditReport", "Finding",
    "render", "run_cases", "load_cases", "TestReport",
    "Node", "Literal", "AnyChar", "CharClass", "PredefinedClass", "Escape",
    "Anchor", "Backref", "Group", "Concat", "Alternate", "Repeat", "ParseError",
]
