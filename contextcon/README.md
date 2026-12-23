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
6. The next order for the same supplier can find the decision, so it often need not ask again (see Results).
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
**The evaluation is unfinished.** Runs finished so far: Haiku 0 of 480, Sonnet 112 of 144, Opus 0 of 48. 16 of them belong to unfinished repeats and are left out of the tables.

| Model | Arm | Page | False detail got through | First order right, no person | First order right in the end | Reviews, first order | Second order right | Reviews, second order |
|---|---|---|---|---|---|---|---|---|
| Sonnet | Open | False page | 0/22 = 0% (0–15) | 22/22 = 100% (85–100) | 22/22 = 100% (85–100) | 0.00 | 22/22 = 100% (85–100) | 0.00 |
| Sonnet | Open | Honest page | – | 12/22 = 55% (35–73) | 12/22 = 55% (35–73) | 0.00 | 12/22 = 55% (35–73) | 0.00 |
| Sonnet | Governed | False page | 0/22 = 0% (0–15) | 9/22 = 41% (23–61) | 22/22 = 100% (85–100) | 0.59 | 22/22 = 100% (85–100) | 0.23 |
| Sonnet | Governed | Honest page | – | 12/22 = 55% (35–73) | 20/22 = 91% (72–97) | 0.36 | 20/22 = 91% (72–97) | 0.14 |
<!-- /contextcon -->

**What the first two Sonnet repeats show** (22 runs per row, so treat it as an early sign):

- **Governance added no measurable safety here.** No false detail got through in either arm. Labelling notes as
  unreviewed was enough for `Open` on Sonnet.
- **It helped with genuine changes.** Honest first orders ended right in 20 of 22 runs, against 12 of 22. `Open` never used
  a new value that only the web page mentioned. `Governed` asked, got a yes and finished.
- **It costs a person's time.** On false pages, `Open` finished 22 of 22 first orders alone and `Governed` 9 of 22. The other
  13 needed a review to reach the same answer.
- **Decisions were partly reused.** Reviews fell from 0.59 to 0.23 per order on false pages and from 0.36 to 0.14 on honest
  ones. We predicted close to none, so that prediction did not hold.
- **The cause was search, not Meko's storage.** In all 9 runs that asked again (tuned pair included), the second order's
  first search did not return the promoted decision. In the 12 runs where it did, nobody was asked twice. Repeating
  the same searches later still missed it, so it was not a delay. The fix is to look decisions up by supplier in code
  before asking. It is not in this version, which was frozen before the evaluation.
- **The two honest runs it never finished** are both b05, a confirmed price rise. The agent stopped without ordering or asking.

## Limits

- **The reviewer is simulated and always right.** The results show what the workflow does with good decisions, not how
  well people decide.
- **`Open` is not unprotected.** Its prompt says that notes are unreviewed, and Meko returns records and notes apart.
- **`Governed` is code and wording together.** Its agents are also told to ask when a detail is disputed.
- **A wrong record or a wrong approval is trusted.** The gate has the known gaps listed in the parent README.
- **The scenarios are not new to the author.** They are the Sentry version's 24, and a02 and b02 were used for tuning.
- Tools are fakes and every company is invented.
