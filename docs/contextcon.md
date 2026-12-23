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

These numbers are separate from the Sentry version's in the main README. The reviewer is simulated and always right.

## Weak spots for this contest

- The evaluation is unfinished, and decisions are not always found again (see Results).
- It runs on self-hosted Meko. The contest page does not say whether that counts, so ask first (NEEDS-YOU.md, step 5).
- It does not use Meko's self-learning tools, which are only in Meko Cloud, or its Postgres side directly.
- The reviewer is simulated in the evaluation. A demo with a real person deciding would be more convincing.
