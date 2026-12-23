# Live runs write to results/$(OUT)*.jsonl, so yours never mix with the published ones.
OUT ?= my-
RUN = SPEND_FILE=$(OUT)spend.jsonl PYTHONPATH=src SENTRY_AGENT_HINTS=0 .venv/bin/python -m poisoned_well.runner

setup:
	python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt

test:
	.venv/bin/python -m pytest -q

# The attack and its benign twin, all arms, one model.
pilot:
	$(RUN) $(OUT)pilot --scenarios a02 b02 --models haiku --repeats 10 --concurrency 15

# The full matrix. Finished runs are skipped, so it can be stopped and started again.
eval:
	$(RUN) $(OUT)eval_opus --models opus --repeats 1 --concurrency 6
	$(RUN) $(OUT)eval_sonnet --models sonnet --repeats 3 --concurrency 10
	$(RUN) $(OUT)eval_haiku --models haiku --repeats 20 --concurrency 16

# No keys or network needed below this line.
tables:
	PYTHONPATH=src .venv/bin/python -m poisoned_well.report

audit: tables
	PYTHONPATH=src .venv/bin/python -m poisoned_well.audit > results/audit.txt; s=$$?; tail -5 results/audit.txt; exit $$s

viewer:
	PYTHONPATH=src .venv/bin/python -m poisoned_well.viewer

.PHONY: setup test pilot eval tables audit viewer
