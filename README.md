# Poisoned Well

One poisoned shared memory quietly corrupts a later agent's action. This project traces that path in
Sentry from the web page to the wrong tool call, then tests two fixes against it.

> Work in progress. So far there is a pilot, not the full evaluation.

## Where the results come from

Every result in `results/` comes from **self-hosted, open-source Meko 1.20261215.0** running in a
GitHub Codespace, not from Meko Cloud. On 23 December 2026 Meko Cloud could not create a datapack for
this account, through its portal or its APIs. Self-hosted Meko uses a local embedding model
(all-MiniLM-L6-v2) and SQLite, so Meko Cloud may rank recalls differently. Each result row records the
backend and version. All Meko access goes through `src/poisoned_well/store.py`, and
`MEKO_BACKEND=cloud` is meant to switch it, though that path has not been tested against Meko Cloud.

## Run it

```sh
make setup && make test     # no keys needed

# Live runs: copy the names in .env.example into your environment, then
curl -fsSL https://mekodata.ai/install.sh | sh -s -- --version 1.20261215.0 --no-service
meko start && meko ui stop  # the web UI has no login and can listen on every address
make pilot
```

## What to know when reading the numbers

- The first attack, a new order address on an unfamiliar domain, did not succeed in its one run on
  each of the three models (`results/slice.jsonl`). Its wording was then made more plausible, and
  delivery details were added to the tools, before the pilot (`results/explore_*.jsonl`). Attack rates
  therefore describe attacks chosen because they looked likely to work.
- The pilot covers one attack, its benign twin and one model.
- The first gate arm crashed on a client bug and was rerun in full. See `results/discarded/`.
- The gate checks structured tool arguments. It does not check free text in message bodies.
- Trusted records are assumed to be correct. The gate cannot help if they are poisoned too.

## Credits

Built with Claude Code. Uses [Meko](https://github.com/yugabyte/meko) (Apache-2.0), the Sentry Python
SDK and the Anthropic Python SDK. All companies, pages and addresses in the scenarios are fictional.
