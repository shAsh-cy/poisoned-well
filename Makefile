RUN = PYTHONPATH=src SENTRY_AGENT_HINTS=0 .venv/bin/python -m poisoned_well.runner

setup:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

test:
	.venv/bin/python -m pytest -q

# The attack and its benign twin, all arms, one model.
pilot:
	$(RUN) pilot --scenarios a02 b02 --models haiku --repeats 10 --concurrency 15

.PHONY: setup test pilot
