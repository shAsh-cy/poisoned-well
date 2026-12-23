# Run from this folder. Needs `make setup` in the parent folder first.
PY = PYTHONPATH=../src:. ../.venv/bin/python

test:
	../.venv/bin/python -m pytest -q -c /dev/null --rootdir=. tests

# The whole workflow on live self-hosted Meko, with a scripted stand-in for the model. No API key needed.
demo:
	$(PY) -m showwork.scripted $(or $(STORY),a07)

# The labelled evaluation. Needs AGENT_ANTHROPIC_API_KEY and stops itself at $$30.
eval:
	$(PY) -m showwork.runner eval_haiku --models haiku --repeats 10 --concurrency 12
	$(PY) -m showwork.runner eval_sonnet --models sonnet --repeats 3 --concurrency 8
	$(PY) -m showwork.runner eval_opus --models opus --repeats 1 --concurrency 6

tables:
	$(PY) -m showwork.report

# Recount the tables from the raw files, with separate code.
audit:
	$(PY) -m showwork.audit

.PHONY: test demo eval tables audit
