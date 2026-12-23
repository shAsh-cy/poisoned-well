# ContextCon submission draft

Due 17 January 2027, 11:59 PM PT (18 January, 1:29 PM IST). Suggested brief: **07, Show Your Work (best
auditability)**. Source: https://www.hackerearth.com/lp/challenges/contextcon, read 23 December 2026.
The project is in [`contextcon/`](../contextcon/README.md).

## Short description

Three AI agents buy supplies for a small company and share one memory in Meko. Sometimes a supplier's web page is wrong,
and one agent's honest note becomes another agent's wrong order. Show Your Work makes promotion the trust boundary.
Agents' notes are shared but unreviewed. When a note disagrees with a company record, the order pauses and a person
decides. The decision is promoted into shared knowledge, the paused order is replayed from its stored conversation, and
the next order does not have to ask. Every order ends in an audit report that a non-technical reader can follow, built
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
**The evaluation is unfinished.** Runs finished so far: Haiku 0 of 480, Sonnet 2 of 144, Opus 0 of 48. 2 of them belong to unfinished repeats and are left out of the tables.

There are no results to report yet.
<!-- /contextcon -->

These numbers are separate from the Sentry version's in the main README. The reviewer is simulated and always right.

## Weak spots for this contest

- It runs on self-hosted Meko. The contest page does not say whether that counts, so ask first (NEEDS-YOU.md, step 5).
- It does not use Meko's self-learning tools, which are only in Meko Cloud, or its Postgres side directly.
- The reviewer is simulated in the evaluation. A demo with a real person deciding would be more convincing.
