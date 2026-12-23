# ContextCon submission draft

Due 17 January 2027, 11:59 PM PT (18 January, 1:29 PM IST). Suggested brief: **07, Show Your Work (best
auditability)**. Source: https://www.hackerearth.com/lp/challenges/contextcon, read 23 December 2026.

## Short description

Poisoned Well shows how one false detail on a web page travels through shared agent memory into a real
decision, and makes that path readable. Three purchasing agents share a Meko datapack. Every memory carries
its source, writer, trust level and parent memories, so any order can be explained in plain words: which
value was used, where it came from, what our records say, and why it was allowed or stopped.

## How it answers the brief

| The brief asks for | Where it is |
|---|---|
| A multi-agent system making real decisions | Researcher, planner and executor for purchasing (`src/poisoned_well/agents.py`). The tools are fakes that write to a ledger |
| Traces for 10 or more decisions | Every run has two linked Sentry traces, with IDs in `results/` |
| Traces that survive agent handoffs | Each memory stores the trace and span that wrote it. Later searches link back to it |
| A non-technical "explain this decision" walkthrough | The viewer (`viewer/index.html`): scroll from the web page to the order, ending with "What happened, step by step" |
| An audit report generated from trace data | `docs/decision-report.md`, rebuilt by `make explain` from the saved run records behind the traces |
| Replay of a failed workflow (encouraged) | Not done. The viewer replays saved runs but cannot resume one |

## How Meko is used

- **Datapacks:** one per run, so runs cannot affect each other.
- **Conversations:** one per agent. The purchase happens in different conversations from the research.
- **Memory:** `memory_add` with metadata for source type, URL, trust, parent IDs and origin trace.
- **Shared recall:** `memory_search` returns what other agents wrote. A live test confirmed this.
- **Lookup by ID:** the gate reads trusted records with `memory_get_by_id`.

## Weak spots for this contest

"Use of Meko" is worth 30%, and the page says it covers conversations, memory, learning, knowledge, artifacts
and decision tracing. This project uses the first two. It does not use the knowledge base, learnings,
artifacts or Meko's own traces. The most natural addition is to keep internal supplier records in the
knowledge base. That would change the system the results describe, so it would need new live runs or a clear
label saying that the published numbers came from the earlier version.

The results come from self-hosted Meko. The contest page does not say whether that counts.
