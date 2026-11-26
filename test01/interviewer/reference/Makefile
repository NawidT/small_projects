PYTHON ?= python3
export PYTHONPATH := backend
export NEXLOAN_DB ?= $(CURDIR)/nexloan.db

.PHONY: dev seed reset-db test

dev: seed
	$(PYTHON) -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

seed:
	$(PYTHON) -m app.seed

reset-db:
	rm -f "$(NEXLOAN_DB)"
	$(PYTHON) -m app.seed

test:
	$(PYTHON) -m pytest tests -q
