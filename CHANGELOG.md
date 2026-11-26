# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and adheres
to [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-26

### Added

- Hand-written recursive-descent parser producing a span-annotated AST with no
  dependency on private CPython regex internals.
- Natural-language explainer in Simplified Chinese and English.
- Static ReDoS auditor with rules `RS1001`–`RS1004`.
- Cross-engine compatibility/portability checks `RS2001`–`RS2005`.
- Reporters: text, JSON, Markdown and SARIF 2.1.0.
- Declarative batch test runner (JSON / JSONL).
- CLI subcommands: `parse`, `explain`, `audit`, `check`, `test`.
- Python library API re-exported from the package root.
- MIT license, contributing guide, three-language README, CI workflow.
