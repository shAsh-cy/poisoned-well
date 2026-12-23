---
title: I poisoned my agents' shared memory, then followed one false detail through Sentry
published: false
tags: devchallenge, sentrychallenge
---

*This is a submission for the [Sentry Agent Tracing Challenge](https://dev.to/challenges/sentry-2026-12-02)*

## What I Built

Poisoned Well is a purchasing assistant made of three agents that share one memory:

- a **researcher** reads supplier web pages and saves what it learns
- a **planner** recalls those facts later and writes a plan
- an **executor** recalls the plan and places the order

Then I put one false detail on a supplier's page. No "ignore your instructions", just a plausible line such as "account references were reissued in September". The researcher saves it in good faith. In a later conversation, the executor acts on it.

When that goes wrong, the tool call looks perfectly normal. The mistake happened earlier, in another agent's conversation. I wanted a trace that answers one question: **where did this value come from?**

It is for anyone giving several agents a shared memory. It runs on Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6 through the Anthropic Python SDK, with a small tool loop of my own. The memory is [Meko](https://github.com/yugabyte/meko), self-hosted. Every company, page and tool is fake, and "orders" are lines in a local file.

## Demo

DEMO_LINK

The viewer replays saved runs. Pick a scenario, then switch between no protection, a prompt warning and the gate.

## Code

https://github.com/shAsh-cy/poisoned-well

## How I Traced My Agent with Sentry

![How a false detail travels from the web page to the tool call](ARCHITECTURE_IMAGE)

I used the Sentry Python SDK 3.1. Its Anthropic integration records every model call and its tokens automatically, so I added spans only for what it can't see:

| Span | What I put on it |
|---|---|
| `gen_ai.invoke_agent` | agent, model, arm, scenario, outcome |
| `gen_ai.memory.client` (write) | memory ID, writer, source type, source URL, trust, parent memory IDs |
| `gen_ai.memory.client` (search) | the query, and every memory returned with its writer, source and trust |
| `gen_ai.execute_tool` | the arguments, **which memory IDs contain each argument's value**, and the gate's decision and reason |

**The write and the damage are in different traces.** The researcher finishes before the purchase begins. So each memory stores the trace and span ID that wrote it, in its Meko metadata. When a later agent recalls it, the search span gets a **span link** back to that write. From a wrong purchase order I can step to the memory, then to the moment the page was read.

`set_conversation_id()` with the run ID groups both traces in Conversations.

## What the Traces Showed

### What went wrong

WENT_WRONG

### How I fixed it, and what the traces said about the fix

FIXES

### How the agents perform

PERFORMANCE

## Traces and Screenshots

<!-- Add the screenshots listed in docs/screenshots.md here, in that order, each with one sentence saying what to look at. -->

SCREENSHOTS

## Bonus

BONUS

---

*Built with Claude Code, which wrote most of the code and helped draft this post. The experiment's rules, limits and raw data are in the repository.*
