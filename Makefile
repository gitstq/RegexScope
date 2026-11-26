# RegexScope -- developer & release automation
# Zero runtime dependencies; only the optional `build` tool is needed to
# produce distribution artifacts.

PYTHON ?= python3
BUILDER := $(PYTHON) -m build

.PHONY: help test coverage lint build clean install check-examples

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

test: ## Run the full unittest suite
	$(PYTHON) -m unittest discover -s tests -v

coverage: ## Run tests with coverage (requires coverage.py)
	$(PYTHON) -m coverage run -m unittest discover -s tests
	$(PYTHON) -m coverage report -m

lint: ## Basic syntax compilation check
	$(PYTHON) -m compileall -q regexscope tests

build: clean ## Build sdist + wheel into dist/
	$(BUILDER) --sdist --wheel --outdir dist

clean: ## Remove build artifacts
	rm -rf build dist *.egg-info regexscope/__pycache__ tests/__pycache__

install: ## Install the package editable
	$(PYTHON) -m pip install -e .

check-examples: ## Run the example CLI flows
	$(PYTHON) -m regexscope explain '(?P<year>\d{4})-\d{2}'
	$(PYTHON) -m regexscope audit '(a+)+$$'
	$(PYTHON) -m regexscope test examples/testcases.json
