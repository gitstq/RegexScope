"""Render RegexScope results into text, JSON, Markdown and SARIF formats."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from .audit import AuditReport

_SEVERITY_EMOJI = {
    "info": "ℹ️",
    "low": "🟢",
    "medium": "🟡",
    "high": "🟠",
    "critical": "🔴",
}


def render_text(report: AuditReport) -> str:
    lines: List[str] = []
    lines.append(f"RegexScope audit: {report.pattern!r}")
    if not report.analyzable:
        lines.append(f"  ❌ Not analyzable: {report.error}")
        return "\n".join(lines)
    lines.append(f"  Severity: {report.severity}   Risk score: {report.score}/100   "
                 f"Findings: {len(report.findings)}")
    if not report.findings:
        lines.append("  ✅ No issues detected.")
        return "\n".join(lines)
    for f in report.findings:
        lines.append("")
        lines.append(f"  {_SEVERITY_EMOJI.get(f.severity, '•')} [{f.severity.upper()}] "
                     f"{f.title}  ({f.rule})")
        lines.append(f"      span={list(f.span)}  category={f.category}")
        lines.append(f"      {f.detail}")
        if f.suggestion:
            lines.append(f"      💡 {f.suggestion}")
    return "\n".join(lines)


def render_json(report: AuditReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def render_markdown(report: AuditReport) -> str:
    lines: List[str] = ["# RegexScope Audit Report", ""]
    lines.append(f"**Pattern:** `{report.pattern}`")
    lines.append("")
    if not report.analyzable:
        lines.append(f"> ❌ Not analyzable: {report.error}")
        return "\n".join(lines)
    lines.append(f"| Severity | Risk score | Findings |")
    lines.append(f"| --- | --- | --- |")
    lines.append(f"| {report.severity} | {report.score}/100 | {len(report.findings)} |")
    lines.append("")
    if not report.findings:
        lines.append("✅ No issues detected.")
        return "\n".join(lines)
    lines.append("| Rule | Severity | Category | Title | Span |")
    lines.append("| --- | --- | --- | --- | --- |")
    for f in report.findings:
        title = f.title.replace("|", "\\|")
        lines.append(f"| {f.rule} | {f.severity} | {f.category} | "
                     f"{title} | {list(f.span)} |")
    lines.append("")
    for f in report.findings:
        lines.append(f"### {_SEVERITY_EMOJI.get(f.severity, '')} {f.title} ({f.rule})")
        lines.append("")
        lines.append(f.detail)
        lines.append("")
        if f.suggestion:
            lines.append(f"> 💡 {f.suggestion}")
            lines.append("")
    return "\n".join(lines)


def render_sarif(report: AuditReport) -> str:
    """Emit a minimal SARIF 2.1.0 document suitable for CI upload."""
    level_map = {
        "info": "note", "low": "note", "medium": "warning",
        "high": "error", "critical": "error",
    }
    results: List[Dict[str, Any]] = []
    for f in report.findings:
        results.append({
            "ruleId": f.rule,
            "level": level_map.get(f.severity, "warning"),
            "message": {"text": f"{f.title}: {f.detail}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": "pattern"},
                    "region": {
                        "startColumn": f.span[0] + 1,
                        "endColumn": f.span[1] + 1,
                    },
                }
            }],
            "properties": {
                "category": f.category,
                "severity": f.severity,
                "suggestion": f.suggestion,
            },
        })
    doc = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "RegexScope",
                    "rules": [{
                        "id": f.rule,
                        "shortDescription": {"text": f.title},
                    } for f in report.findings],
                }
            },
            "results": results,
        }],
    }
    return json.dumps(doc, ensure_ascii=False, indent=2)


def render(report: AuditReport, fmt: str = "text") -> str:
    fmt = fmt.lower()
    if fmt == "text":
        return render_text(report)
    if fmt == "json":
        return render_json(report)
    if fmt == "markdown" or fmt == "md":
        return render_markdown(report)
    if fmt == "sarif":
        return render_sarif(report)
    raise ValueError(f"unknown format: {fmt}")


__all__ = ["render", "render_text", "render_json", "render_markdown", "render_sarif"]
