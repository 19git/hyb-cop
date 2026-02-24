.PHONY: help setup test lint

help:
	@echo "Available commands:"
	@echo "  make setup    - Install dependencies"
	@echo "  make test     - Run all tests"
	@echo "  make lint     - Run linters"

setup:
	pip install -r services/quarantine/requirements.txt

test:
	pytest tests/ -v

lint:
	flake8 services/
	black --check services/
