# RegexScope 🧪

> Zero-dependency, offline-first, deterministic toolkit for parsing, explaining and auditing regular expressions for ReDoS risk
>
> [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md)

🎉 **RegexScope** is a regex toolkit built entirely on the Python standard library. It pulls in no third-party packages and never touches private APIs such as `re._parser`. Instead, a **hand-written recursive-descent parser** turns a regular expression into a position-annotated abstract syntax tree (AST), on top of which RegexScope provides natural-language explanations, ReDoS (regular-expression denial of service) auditing, cross-engine portability checks, declarative batch testing and SARIF reporting. Every computation happens locally: nothing is uploaded, and user input is never executed. It is designed to drop straight into CI as a security gate.

## 🎉 Introduction

Regular expressions are the hardest-to-read fragments of code — and the easiest place to hide a performance landmine. A seemingly harmless `(a+)+$` is enough to send a thread into catastrophic exponential backtracking on crafted input. Commercial scanners typically want a network connection, a licence and an upload of your rules. RegexScope does the opposite:

- **Fully offline**: all analysis runs on your machine; your patterns never leave it.
- **Zero dependencies**: only Python 3.8+ is required — no runtime packages to install.
- **Explainable**: each regex is translated into plain language in Chinese and English, ideal for review and teaching.
- **Measurable**: every rule reports a severity, an exact source span and a remediation hint, with structured output to match.

It works both as a command-line tool and as an importable Python library, suited to code review, dependency auditing, teaching and CI integration.

## ✨ Features

- 🧩 **Hand-written AST parser**: supports literals, character classes, predefined shorthands, escapes, groups (capturing, named, look-around, atomic), quantifiers (greedy and lazy), back-references and alternation — every node carrying a precise text span.
- 🗣️ **Natural-language explanations**: Simplified Chinese and English editions, unfolding semantics level by level in native phrasing — never machine-translated.
- 🛡️ **Static ReDoS auditing**: rules `RS1001`–`RS1004` flag nested quantifiers, overlapping alternation and adjacent overlapping quantifiers — the classic catastrophic-backtracking shapes. Purely static; hostile input is never executed.
- 🌐 **Compatibility checks**: rules `RS2001`–`RS2005` flag variable-length lookbehind, atomic groups, named-group syntax differences and possessive quantifiers — the common traps across Python, JavaScript and PCRE.
- 📊 **Multiple report formats**: plain text, JSON, Markdown and SARIF 2.1.0, ready for GitHub Code Scanning.
- 🧪 **Declarative batch testing**: describe "pattern → input → expectation" in JSON/JSONL and verify behaviour in one shot with structured results.
- 🚦 **CI gate**: the `check` subcommand sets its exit code from a severity threshold, so wiring it into a pipeline is trivial.
- 🔒 **Zero-dependency, offline, deterministic**: identical input always produces identical output.

## 🚀 Quick start

No dependencies to install — clone and run:

```bash
git clone https://github.com/gitstq/RegexScope.git
cd RegexScope
python3 -m regexscope --help
```

Explain a pattern:

```bash
python3 -m regexscope explain '(?P<year>\d{4})-\d{2}'
```

Audit a pattern for safety:

```bash
python3 -m regexscope audit '(a+)+$'
```

Or use it as a library:

```python
from regexscope import parse, to_dict, explain, audit

tree = parse(r"(a+)+$")               # parse into an AST
print(to_dict(tree)["type"])          # Concat
print(explain(r"\d+", lang="en"))     # natural-language explanation
report = audit(r"(a+)+$")             # security audit
print(report.severity, report.score)  # critical 40
```

Install as a CLI (optional):

```bash
pip install .
regexscope --version
```

## 📖 Usage guide

### CLI subcommands

| Command | Purpose | Example |
| --- | --- | --- |
| `parse` | Emit the AST; `-f json\|text` | `regexscope parse 'a{2,4}' -f text` |
| `explain` | Natural-language explanation; `-l zh\|en` | `regexscope explain '^\d+$' -l en` |
| `audit` | Security & portability audit; `-f text\|json\|markdown\|sarif` | `regexscope audit '(a\|aa)+' -f sarif` |
| `check` | CI gate; `--fail-on` sets the threshold | `regexscope check '\d+' '(a+)+' --fail-on high` |
| `test` | Run a case file; `-f text\|json` | `regexscope test examples/testcases.json` |

### Audit rules at a glance

| Rule | Category | Severity | Description |
| --- | --- | --- | --- |
| `RS1001` | ReDoS | 🔴 critical | Nested quantifier — the classic exponential backtrack |
| `RS1002` | ReDoS | 🟠 high | Unbounded quantifier nested in another |
| `RS1003` | ReDoS | 🟠 high | Quantified group with overlapping alternatives |
| `RS1004` | ReDoS | 🟡 medium | Adjacent overlapping quantifiers |
| `RS2001` | Compatibility | 🟠 high | Variable-length lookbehind |
| `RS2002` | Portability | 🟢 low | Atomic group depends on Python version |
| `RS2003` | Portability | ℹ️ info | Python-specific named-group syntax |
| `RS2004` | Portability | ℹ️ info | Lazy wildcard can match the empty string |
| `RS2005` | Compatibility | 🟢 low | Possessive quantifiers unsupported by Python `re` |

### CI integration

```yaml
- name: Audit regex patterns
  run: python -m regexscope check '\d{2,4}' '(a+)+$' --fail-on high
```

When a finding at `high` or above is present, the command exits non-zero and fails the pipeline. To upload SARIF to GitHub Code Scanning:

```bash
python -m regexscope audit '(a+)+$' -f sarif > results.sarif
```

### Test-case format

`examples/testcases.json` shows the full shape:

```json
[
  {"pattern": "\\d+", "input": "order-12345", "expect": "match"},
  {"pattern": "^[A-Za-z0-9_]{3,16}$", "input": "ab", "expect": "no-match"},
  {"pattern": "(?P<year>\\d{4})", "input": "2026", "expect": "group", "value": "2026", "group": 1}
]
```

`expect` accepts `match`, `no-match` and `group`.

## 💡 Design & iteration

- **v1.0.0 — built from scratch**: the first idea was to wrap `re._parser`, but it is a private CPython module whose layout changed after 3.11 and was removed in 3.13, making cross-version determinism impossible. A hand-written recursive-descent parser was written instead: a few hundred extra lines of code bought a fully controlled AST, exact source spans and genuine zero-dependency status.
- **The auditing philosophy**: ReDoS is an approximation of an undecidable problem. We chose to "report suspicious shapes conservatively" rather than "prove a vulnerability exists" — a better fit for a lint tool: better one extra warning than one missed pattern that could take down a service. Auditing stays purely static and never feeds user input into the engine to trigger real backtracking.
- **Evolution of report formats**: starting with plain text only, JSON (machine consumption), Markdown (PR comments) and SARIF (CI gates) were added over time. All formats share a single `AuditReport` data structure while the renderers stay independent.
- **Adding the compatibility dimension**: in practice, the same regex behaving differently under Python and JavaScript is a recurring pain point, so `RS2001`–`RS2005` were added — making the tool useful not just for security, but for portability too.

## 📦 Packaging & deployment

The one-shot script `build.sh` chains the syntax check, unit tests, CLI smoke tests, build and checksum generation:

```bash
./build.sh                  # run checks; skip packaging if 'build' is absent
./build.sh --install-build  # install 'build' and produce artifacts in dist/
```

Or with Make:

```bash
make test     # unit tests
make lint     # syntax compilation check
make build    # sdist + wheel into dist/
```

The artifacts include a source archive (`.tar.gz`) and a universal wheel (`.whl`, `py3-none-any`), with SHA-256 checksums in `dist/SHA256SUMS.txt`. Being pure Python, the wheel is cross-platform and installs directly on Windows, macOS and Linux:

```bash
pip install regexscope-1.0.0-py3-none-any.whl
```

There are no runtime dependencies; `python -m regexscope` and `regexscope` are equivalent.

## 🤝 Contributing

Contributions are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) first. Commits follow the Angular convention (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`, etc.). Development flow:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make test
```

Please add unit tests for new behaviour and keep all three README translations in sync. For security issues, open an issue with a minimal reproducible pattern — never include real credentials or private data.

## 📄 License

RegexScope is released under the [MIT License](LICENSE). You may freely use, copy, modify, merge, publish, distribute, sublicense and/or sell the software, provided the copyright and permission notices are retained. The software is provided "as is", without warranty of any kind, express or implied.
