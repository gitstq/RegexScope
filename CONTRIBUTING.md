# Contributing to RegexScope

Thanks for your interest in improving RegexScope! This document explains the
workflow and conventions used by the project.

## Ground rules

- RegexScope is **zero-dependency at runtime**. Do not add third-party imports
  to anything under `regexscope/`. Development-only tooling is fine.
- Keep the parser deterministic: no use of `re`, `sre_parse` or `re._parser`
  inside the parsing/analysis code.
- Explain changes in both code comments and, where user-facing, all three
  README translations (简体中文 / 繁體中文 / English).

## Development setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
make test
```

## Commit convention

We follow the [Angular commit convention](https://www.conventionalcommits.org/):

```
feat(audit): add possessive quantifier detection
fix(parser): correct span for escaped literals
docs(readme): update quick-start example
refactor(explainer): simplify quantifier phrasing
test(cli): cover check command threshold
chore: bump version to 1.0.0
```

Allowed types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `build`,
`perf`, `ci`.

## Pull requests

1. Fork and create a feature branch from `main`.
2. Add or update unit tests for your change.
3. Run `make test` and ensure everything passes.
4. Open a PR describing the problem and the fix. Keep one logical change per PR.

## Reporting security issues

If you discover a flaw in the ReDoS analysis itself or a way to bypass a CI
gate, please open an issue with a minimal reproducible pattern. Do not include
real credentials or private data.

## License

By contributing you agree that your contributions are licensed under the MIT
License.
