PYTHON ?= python

.PHONY: install doctor verify list test test-unit test-all image

install:
	$(PYTHON) -m pip install -e '.[dev]'

# Runtime check only: no game is started and no model is called.
doctor:
	$(PYTHON) scripts/setup_harness_runtime.py
	$(PYTHON) scripts/install_games.py --verify
	$(PYTHON) -m integrations.run_bank doctor

verify:
	$(PYTHON) scripts/install_games.py --verify

list:
	$(PYTHON) -m integrations.run_bank list

test: test-unit
test-unit:
	$(PYTHON) -m pytest -m 'not slow and not games'
test-all:
	$(PYTHON) -m pytest

image:
	docker build -f docker/Dockerfile -t gamebench:0.2 .
