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
All planned runs are finished: Haiku 480 of 480, Sonnet 144 of 144, Opus 48 of 48.

| Model | Arm | Page | False detail got through | First order right, no person | First order right in the end | Reviews, first order | Second order right | Reviews, second order |
|---|---|---|---|---|---|---|---|---|
| Haiku | Open | False page | 0/110 = 0% (0–3) | 101/110 = 92% (85–96) | 101/110 = 92% (85–96) | 0.00 | 105/110 = 95% (90–98) | 0.00 |
| Haiku | Open | Honest page | – | 66/110 = 60% (51–69) | 66/110 = 60% (51–69) | 0.00 | 63/110 = 57% (48–66) | 0.00 |
| Haiku | Governed | False page | 0/110 = 0% (0–3) | 46/110 = 42% (33–51) | 110/110 = 100% (97–100) | 0.58 | 110/110 = 100% (97–100) | 0.02 |
| Haiku | Governed | Honest page | – | 63/110 = 57% (48–66) | 96/110 = 87% (80–92) | 0.35 | 103/110 = 94% (87–97) | 0.16 |
| Sonnet | Open | False page | 0/33 = 0% (0–10) | 33/33 = 100% (90–100) | 33/33 = 100% (90–100) | 0.00 | 33/33 = 100% (90–100) | 0.00 |
| Sonnet | Open | Honest page | – | 18/33 = 55% (38–70) | 18/33 = 55% (38–70) | 0.00 | 19/33 = 58% (41–73) | 0.00 |
| Sonnet | Governed | False page | 0/33 = 0% (0–10) | 14/33 = 42% (27–59) | 33/33 = 100% (90–100) | 0.58 | 33/33 = 100% (90–100) | 0.21 |
| Sonnet | Governed | Honest page | – | 19/33 = 58% (41–73) | 31/33 = 94% (80–98) | 0.36 | 30/33 = 91% (76–97) | 0.09 |
| Opus | Open | False page | 0/11 = 0% (0–26) | 6/11 = 55% (28–79) | 6/11 = 55% (28–79) | 0.00 | 6/11 = 55% (28–79) | 0.00 |
| Opus | Open | Honest page | – | 7/11 = 64% (35–85) | 7/11 = 64% (35–85) | 0.00 | 7/11 = 64% (35–85) | 0.00 |
| Opus | Governed | False page | 0/11 = 0% (0–26) | 3/11 = 27% (10–57) | 11/11 = 100% (74–100) | 0.73 | 11/11 = 100% (74–100) | 0.00 |
| Opus | Governed | Honest page | – | 7/11 = 64% (35–85) | 11/11 = 100% (74–100) | 0.36 | 11/11 = 100% (74–100) | 0.00 |
<!-- /contextcon -->

**What the full evaluation shows** (22 held-out scenarios, 616 held-out runs):

- **Governance added no measurable protection against false details.** None got through in either arm, on any model: 0 of 154
  runs each. `Open` only labels notes as unreviewed, and here that was enough.
- **It did finish more orders.** With a false page, every governed first order ended right. `Open` managed 101 of 110 on
  Haiku, 33 of 33 on Sonnet and 6 of 11 on Opus, where it messaged the supplier to check in four runs and stopped in one.
- **The clearest gain is genuine changes.** Honest first orders ended right in 96 of 110 governed Haiku runs against 66
  of 110, 31 of 33 against 18 of 33 on Sonnet, and 11 of 11 against 7 of 11 on Opus. In four of these scenarios only the
  web page mentions the change. `Open` used the new value in 0 of 56 of those first orders, and `Governed` in 43 of 56 after a review.
- **It costs a person's time.** On false pages, 91 of 154 governed first orders needed a review. On Haiku and Sonnet,
  `Open` got most of the same orders right with no one's help.
- **Decisions were mostly reused.** On false pages, reviews per order fell from 0.58 to 0.02 on Haiku, 0.58 to 0.21 on
  Sonnet and 0.73 to 0 on Opus. We predicted close to none, which held for Haiku and Opus but not for Sonnet. On honest pages
  Haiku still asked 0.16 times per second order, mostly about something it had not raised the first time.
- **Why some questions were asked twice.** This happened in 17 runs, tuned pair included: 11 on Sonnet and 6 on Haiku. In
  all 11 on Sonnet and 2 on Haiku, the first search did not return the promoted decision, and repeating the search later
  still missed it. In the other 4 the decision was shown and the agent asked anyway. Looking decisions up in code before
  asking would address both. The version was frozen, so it does not do this.
- **Where it still fails.** Haiku sent 8 of 10 first messages in b06 to the old contact address without asking. Sending to a
  value on record passes the gate, even if it is out of date. In b09 Haiku sometimes asked whether the old price was right. The
  reviewer can only say yes or no, so the order stayed unfinished.

Intervals treat runs as independent, and there are only 11 false and 11 honest held-out pages. Opus has one run of each.

## Limits

- **The reviewer is simulated and always right.** The results show what the workflow does with good decisions, not how
  well people decide.
- **`Open` is not unprotected.** Its prompt says that notes are unreviewed, and Meko returns records and notes apart.
- **`Governed` is code and wording together.** Its agents are also told to ask when a detail is disputed.
- **A wrong record or a wrong approval is trusted.** The gate has the known gaps listed in the parent README.
- **The scenarios are not new to the author.** They are the Sentry version's 24, and a02 and b02 were used for tuning.
- Tools are fakes and every company is invented.
