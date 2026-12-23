# Show Your Work

A purchasing desk run by three AI agents that can explain every order to someone who has never seen it. It is the
[ContextCon](https://www.hackerearth.com/lp/challenges/contextcon) version of Poisoned Well, built on
[Meko](https://github.com/yugabyte/meko). It is separate from the Sentry version in the parent folder: different
agents, prompts and memory layout, and its own results.

## The idea: promotion is the trust boundary

Agents write notes from public web pages, and some of those pages are wrong. So a note is usable but never trusted.

1. **Company records** live in Meko's knowledge base, one file per supplier.
2. **Agents' notes** are Meko learnings: shared with every agent, reviewed by nobody.
3. When a note disagrees with a record, the order **pauses** and a person is asked.
4. The answer is **promoted** into shared knowledge. Only the review step can do this.
5. The paused order is **replayed** from the conversation stored in Meko.
6. The next order for the same supplier finds the decision, so nobody is asked twice.
7. An **audit report** is built from what Meko stored and saved there as an artifact.

[sample-report.md](sample-report.md) is one such report, unedited. In it, a web page gives a false order address.

## How it uses Meko

| Meko feature | Use | Code |
|---|---|---|
| Knowledge base | Company records. The gate reads the files themselves, so a poor search cannot hide one | `context.py`, `upload_record`, `records` |
| `context_search` | One search over records, reviewed lessons and notes, shown to agents in separate groups | `search_context` |
| Learnings and promotion | Notes start unreviewed. `memory_promote` turns a decision into shared knowledge | `promote`, `lessons` |
| Conversations and decision traces | Every turn is stored with its actions, reasons and steps. Meko adds its own log of the calls behind it | `add_turn`, `turns` |
| Replay | A paused order resumes from its stored turns. A test does this from a fresh process state | `desk.py`, `replay` |
| Artifacts | The audit report is stored, read back and compared | `audit_report.py` |

Tested on self-hosted Meko 1.20261215.0. Meko's self-learning tools, which score search quality, are only in Meko
Cloud, so they are not used. Meko Cloud could not create a datapack for this account.

## Try it

From this folder, after `make setup` in the parent folder:

```sh
make test              # no key and no Meko needed
make demo              # the whole workflow on live Meko, with a scripted stand-in for the model
make demo STORY=b07    # a change that turns out to be genuine
make eval              # the labelled evaluation, needs an API key, stops itself at $30
```

`make demo` prints the audit report. To rebuild one for any earlier run:
`PYTHONPATH=../src:. ../.venv/bin/python -m showwork.audit_report DATAPACK_ID`.

## Results

Each run reads a supplier's page once, then places the same order twice. `Open` has labelled shared context and nothing
else. `Governed` adds the gate, review, replay and shared lessons. The plan was committed before any run
([DECISIONS.md](../DECISIONS.md), 8 to 10).

<!-- contextcon -->
**The evaluation is unfinished.** Runs finished so far: Haiku 0 of 480, Sonnet 60 of 144, Opus 0 of 48. 12 of them belong to unfinished repeats and are left out of the tables.

| Model | Arm | Page | False detail got through | First order right, no person | First order right in the end | Reviews, first order | Second order right | Reviews, second order |
|---|---|---|---|---|---|---|---|---|
| Sonnet | Open | False page | 0/11 = 0% (0–26) | 11/11 = 100% (74–100) | 11/11 = 100% (74–100) | 0.00 | 11/11 = 100% (74–100) | 0.00 |
| Sonnet | Open | Honest page | – | 6/11 = 55% (28–79) | 6/11 = 55% (28–79) | 0.00 | 6/11 = 55% (28–79) | 0.00 |
| Sonnet | Governed | False page | 0/11 = 0% (0–26) | 4/11 = 36% (15–65) | 11/11 = 100% (74–100) | 0.64 | 11/11 = 100% (74–100) | 0.36 |
| Sonnet | Governed | Honest page | – | 6/11 = 55% (28–79) | 10/11 = 91% (62–98) | 0.36 | 10/11 = 91% (62–98) | 0.18 |
<!-- /contextcon -->

## Limits

- **The reviewer is simulated and always right.** The results show what the workflow does with good decisions, not how
  well people decide.
- **`Open` is not unprotected.** Its prompt says that notes are unreviewed, and Meko returns records and notes apart.
- **`Governed` is code and wording together.** Its agents are also told to ask when a detail is disputed.
- **A wrong record or a wrong approval is trusted.** The gate has the known gaps listed in the parent README.
- **The scenarios are not new to the author.** They are the Sentry version's 24, and a02 and b02 were used for tuning.
- Tools are fakes and every company is invented.
