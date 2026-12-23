# ContextCon submission draft

Due 17 January 2027, 11:59 PM PT (18 January, 1:29 PM IST). Suggested brief: **07, Show Your Work (best
auditability)**. Source: https://www.hackerearth.com/lp/challenges/contextcon, read 23 December 2026.
The project is in [`contextcon/`](../contextcon/README.md).

## Short description

Three AI agents buy supplies for a small company and share one memory in Meko. Sometimes a supplier's web page is wrong,
and one agent's honest note becomes another agent's wrong order. Show Your Work makes promotion the trust boundary.
Agents' notes are shared but unreviewed. When a note disagrees with a company record, the order pauses and a person
decides. The decision is promoted into shared knowledge, the paused order is replayed from its stored conversation, and
the next order can reuse it. Every order ends in an audit report that a non-technical reader can follow, built
only from what Meko stored.

## How it answers the brief

| The brief asks for | Where it is |
|---|---|
| A multi-agent system making real decisions | Researcher, planner and executor, in `contextcon/showwork/desk.py`. The tools are fakes that write to a ledger |
| Traces for 10 or more decisions | Every turn is stored in Meko with its actions, reasons and call log. The report is saved with every run in `contextcon/results/` |
| Traces that survive agent handoffs | The report joins the researcher's notes, the planner's plan, the review and each attempt at the order |
| A non-technical "explain this decision" walkthrough | [`contextcon/sample-report.md`](../contextcon/sample-report.md), and the animated viewer of the Sentry version |
| An audit report generated from trace data | `audit_report.py` builds it from Meko and stores it as an artifact |
| Replaying a failed workflow (encouraged) | A paused order resumes from its stored conversation. `test_live_replay_from_a_fresh_desk` checks it on live Meko |

## How Meko is used

Knowledge base for company records, learnings for agents' notes, promotion for reviewed decisions, `context_search` across
all of them, conversations and decision traces for evidence and replay, and artifacts for the audit report. The table in
[`contextcon/README.md`](../contextcon/README.md) links each one to its code.

## Results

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

These numbers are separate from the Sentry version's in the main README. The reviewer is simulated and always right.

## Weak spots for this contest

- The review step added no measurable protection, because labelled notes were already enough. The gain is in finishing
  genuine changes, and it costs a person's time. Say so in the demo.
- Decisions are not always found again (see Results).
- It runs on self-hosted Meko. The contest page does not say whether that counts.
- It does not use Meko's self-learning tools, which are only in Meko Cloud, or its Postgres side directly.
- The reviewer is simulated in the evaluation. A demo with a real person deciding would be more convincing.
