"""Command-line interface for RegexScope."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional, Sequence

from .audit import AuditReport, SEVERITY_ORDER, audit
from .explainer import explain
from .parser import ParseError, parse, to_dict
from .reporter import render
from .tester import load_cases, run_cases
from .version import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="regexscope",
        description="Zero-dependency regex parsing, explanation, ReDoS audit & testing toolkit.",
    )
    parser.add_argument("-v", "--version", action="version",
                        version=f"regexscope {__version__}")
    sub = parser.add_subparsers(dest="command")

    # parse
    p_parse = sub.add_parser("parse", help="parse a pattern into an AST")
    p_parse.add_argument("pattern")
    p_parse.add_argument("-f", "--format", choices=["json", "text"], default="json")

    # explain
    p_explain = sub.add_parser("explain", help="explain a pattern in natural language")
    p_explain.add_argument("pattern")
    p_explain.add_argument("-l", "--lang", choices=["zh", "en"], default="zh")

    # audit
    p_audit = sub.add_parser("audit", help="audit a pattern for ReDoS & portability issues")
    p_audit.add_argument("pattern")
    p_audit.add_argument("-f", "--format",
                         choices=["text", "json", "markdown", "sarif"],
                         default="text")
    p_audit.add_argument("--fail-on", default="medium",
                         choices=list(SEVERITY_ORDER),
                         help="exit non-zero when severity >= threshold (default: medium)")

    # check (CI gate alias)
    p_check = sub.add_parser("check", help="CI gate: audit and fail on high-severity findings")
    p_check.add_argument("patterns", nargs="+")
    p_check.add_argument("--fail-on", default="high", choices=list(SEVERITY_ORDER))

    # test
    p_test = sub.add_parser("test", help="run a JSON/JSONL test-case file")
    p_test.add_argument("path")
    p_test.add_argument("-f", "--format", choices=["text", "json"], default="text")

    return parser


def _fail(parser: argparse.ArgumentParser, message: str, code: int = 2) -> int:
    print(f"regexscope: error: {message}", file=sys.stderr)
    return code


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "parse":
        try:
            tree = parse(args.pattern)
        except ParseError as exc:
            return _fail(parser, str(exc))
        if args.format == "json":
            print(json.dumps(to_dict(tree), ensure_ascii=False, indent=2))
        else:
            print(_tree_text(tree))
        return 0

    if args.command == "explain":
        try:
            print(explain(args.pattern, lang=args.lang))
        except ParseError as exc:
            return _fail(parser, str(exc))
        return 0

    if args.command == "audit":
        report = audit(args.pattern)
        print(render(report, args.format))
        if report.severity == "info":
            return 0
        threshold = SEVERITY_ORDER[args.fail_on]
        return 1 if SEVERITY_ORDER[report.severity] >= threshold else 0

    if args.command == "check":
        worst = "info"
        for pattern in args.patterns:
            report = audit(pattern)
            print(f"[{report.severity}] {pattern!r} "
                  f"(score={report.score}, findings={len(report.findings)})")
            if SEVERITY_ORDER[report.severity] > SEVERITY_ORDER[worst]:
                worst = report.severity
        if SEVERITY_ORDER[worst] >= SEVERITY_ORDER[args.fail_on]:
            return 1
        return 0

    if args.command == "test":
        try:
            cases = load_cases(args.path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return _fail(parser, str(exc))
        report = run_cases(cases)
        if args.format == "json":
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"Total: {report.total}  Passed: {report.passed}  "
                  f"Failed: {report.failed}  {'OK' if report.ok else 'FAIL'}")
            for r in report.results:
                mark = "✓" if r.passed else "✗"
                print(f"  {mark} [{r.index}] {r.pattern!r} on {r.input!r}: "
                      f"expect={r.expect}, actual={r.actual}")
        return 0 if report.ok else 1

    return 0


def _tree_text(node, prefix: str = "", is_last: bool = True) -> str:
    """Render a compact ASCII tree for the ``parse -f text`` command."""
    connector = "└── " if is_last else "├── "
    label = type(node).__name__
    if hasattr(node, "value") and node.value:
        label += f" {node.value!r}"
    if hasattr(node, "symbol") and node.symbol:
        label += f" \\{node.symbol}"
    if hasattr(node, "kind") and isinstance(getattr(node, "kind"), str) \
            and type(node).__name__ in ("Group", "Anchor"):
        label += f" ({node.kind})"
    if isinstance(node, Repeat):
        label += f" {{{node.min_count},{node.max_count}}}"
    lines = [prefix + connector + label]
    children = node.children()
    child_prefix = prefix + ("    " if is_last else "│   ")
    for i, child in enumerate(children):
        lines.append(_tree_text(child, child_prefix, i == len(children) - 1))
    return "\n".join(lines)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
