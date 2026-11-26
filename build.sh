#!/usr/bin/env bash
# One-shot build & self-check script for RegexScope.
# Usage: ./build.sh [--install-build]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"

echo "==> [1/5] Syntax check"
"$PY" -m compileall -q regexscope tests

echo "==> [2/5] Unit tests"
"$PY" -m unittest discover -s tests -v

echo "==> [3/5] CLI smoke tests"
"$PY" -m regexscope explain '\d{4}' >/dev/null
"$PY" -m regexscope audit '(a+)+$' --fail-on critical >/dev/null || true
"$PY" -m regexscope test examples/testcases.json >/dev/null

echo "==> [4/5] Build distributions"
if [ "${1:-}" = "--install-build" ]; then
  "$PY" -m pip install --quiet build
fi
if "$PY" -c 'import build' 2>/dev/null; then
  "$PY" -m build --sdist --wheel --outdir dist
else
  echo "    [skip] 'build' module not installed; re-run with --install-build"
fi

echo "==> [5/5] Checksums"
if [ -d dist ]; then
  (cd dist && sha256sum * > SHA256SUMS.txt && cat SHA256SUMS.txt)
fi

echo "==> Done."
