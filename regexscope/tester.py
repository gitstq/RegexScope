"""Batch verification of regex behaviour against declarative test cases.

A test-case file is a JSON array (or a JSONL file with one object per line).
Each object has the shape::

    {
      "pattern": "\\d+",
      "input": "abc123",
      "expect": "match",           // match | no-match | group
      "value": "123",              // required when expect == "group"
      "group": 0                   // optional group index, default 0
    }

The runner is deterministic, returns structured results and never mutates the
input patterns.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .parser import parse  # re-exported for callers that import from tester


@dataclass
class CaseResult:
    index: int
    pattern: str
    input: str
    expect: str
    passed: bool
    actual: str
    detail: str = ""


@dataclass
class TestReport:
    total: int
    passed: int
    failed: int
    results: List[CaseResult] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.failed == 0

    def to_dict(self) -> dict:
        return {
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "ok": self.ok,
            "results": [
                {
                    "index": r.index,
                    "pattern": r.pattern,
                    "input": r.input,
                    "expect": r.expect,
                    "passed": r.passed,
                    "actual": r.actual,
                    "detail": r.detail,
                }
                for r in self.results
            ],
        }


def load_cases(path: str) -> List[Dict[str, Any]]:
    """Load test cases from a ``.json`` or ``.jsonl`` file."""
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read().strip()
    if not text:
        return []
    if path.lower().endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    data = json.loads(text)
    if isinstance(data, dict) and "cases" in data:
        data = data["cases"]
    if not isinstance(data, list):
        raise ValueError("test-case file must be a JSON array or JSONL")
    return data


def run_case(case: Dict[str, Any], index: int) -> CaseResult:
    pattern = str(case.get("pattern", ""))
    text = str(case.get("input", ""))
    expect = str(case.get("expect", "match"))
    group = int(case.get("group", 0))
    expected_value = case.get("value")
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        return CaseResult(index, pattern, text, expect, False,
                          "compile-error", f"regex error: {exc}")
    match = compiled.search(text)
    if expect == "match":
        passed = match is not None
        actual = "match" if match else "no-match"
    elif expect == "no-match":
        passed = match is None
        actual = "no-match" if match is None else "match"
    elif expect == "group":
        if match is None:
            return CaseResult(index, pattern, text, expect, False,
                              "no-match", "expected a group but no match")
        try:
            actual_value = match.group(group)
        except IndexError as exc:  # pragma: no cover - defensive
            return CaseResult(index, pattern, text, expect, False,
                              "group-error", str(exc))
        passed = actual_value == expected_value
        actual = repr(actual_value)
    else:
        return CaseResult(index, pattern, text, expect, False,
                          "invalid-expect", f"unknown expect: {expect}")
    return CaseResult(index, pattern, text, expect, passed, actual)


def run_cases(cases: List[Dict[str, Any]]) -> TestReport:
    results = [run_case(c, i) for i, c in enumerate(cases)]
    passed = sum(1 for r in results if r.passed)
    return TestReport(total=len(results), passed=passed,
                      failed=len(results) - passed, results=results)


__all__ = ["CaseResult", "TestReport", "load_cases", "run_case", "run_cases"]
