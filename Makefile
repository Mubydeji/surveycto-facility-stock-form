.PHONY: setup test build security all
PY ?= python3
VENV := .venv

setup:
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install -q -r requirements-dev.txt

test: setup
	$(VENV)/bin/python -m pytest -q

# Rebuild the form and the sample data after editing form/spec.py
build: setup
	$(VENV)/bin/python form/build_form.py

security:
	scripts/check_authors.sh
	gitleaks detect --source . --log-opts="--all" --redact --config .gitleaks.toml

all: test security
