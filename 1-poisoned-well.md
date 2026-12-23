# Build brief: Poisoned Well

You are building a new project from scratch tonight. Read this whole file, then write a short plan to `PLAN.md` and start. Do not wait for my approval of the plan. Ask me only when you need a credential, an account action, or a decision that cannot be undone.

## Goal

A multi-agent system in which one poisoned shared memory quietly corrupts a later agent's action, traced end to end in Sentry so a reader can follow the corruption from the web page to the wrong tool call. Then a fix, and an honest before/after comparison.

It will be entered in two contests:

1. **DEV Sentry Agent Tracing Challenge** (due 28 Dec 2026, 1:29 PM IST). Judged on meaningful use of Sentry Agent Tracing, how clearly the traces are explained, and originality. Rules: https://dev.to/challenges/sentry-2026-12-02
2. **HackerEarth ContextCon** (due mid-January 2027). Must use Meko as the context layer. Weights reported as: use of Meko 30%, impact 25%, technical execution 20%, innovation 15%, presentation 10%.

## Hard constraints

- All code is new and starts today. Do not copy in my older repos. If one is useful, add it as a dependency and credit it in the README.
- The agents' own API calls use `AGENT_ANTHROPIC_API_KEY`, never `ANTHROPIC_API_KEY`. The second one is paying for this Claude Code session.
- API credits expire tonight. Every live agent run must be finished by 00:30 IST. Writing and polish can happen later without the API.
- Never invent or estimate a result. Every number in the README or the post must come from a file in `results/`. If the attack fails, report that.
- Everything is sandboxed. Tools are fakes that write to local files. No real emails, payments, third-party sites or real people's data. The poisoned page is a local fixture.
- Secrets live in `.env`, which is git-ignored from the first commit. Ship `.env.example`.
- Commit often with plain messages. No co-author or "generated with" trailers.

## Read these docs before coding

Library details move fast, so check rather than rely on memory:

- Sentry overview: https://docs.sentry.io/platforms/python/agent-tracing/
- Sentry + Anthropic: https://docs.sentry.io/platforms/python/agent-tracing/anthropic.md
- Sentry manual spans: https://docs.sentry.io/platforms/python/agent-tracing/manual-instrumentation.md
- Meko programmatic access: https://docs.mekodata.ai/use-meko/connect/connect-programmatically/
- Meko API keys: https://docs.mekodata.ai/use-meko/api-keys/
- Meko MCP tools: https://docs.mekodata.ai/reference/mcp-server/
- Claude prices: https://platform.claude.com/docs/en/about-claude/pricing

What I already know from those pages:

- Meko's MCP endpoint is `https://mcp.mekodata.ai/mcp`. Relevant tools are `conversation_create`, `memory_add` (accepts `metadata`), `memory_search`, `context_search`, `memory_get_by_id` and `track_token_usage`.
- Meko documents `agent_id` as trace attribution on searches, **not** as a filter. So one agent can recall what another wrote. That is the crux of this project. Verify it with a live test.
- Sentry spans use `sentry.op` values `gen_ai.invoke_agent`, `gen_ai.chat` and `gen_ai.execute_tool`. Model and tool spans are siblings under the agent span. Use `sentry_sdk.ai.set_conversation_id()` to tie a run together.
- Sentry's Anthropic integration switches on automatically. Avoid double-counting tokens by also adding manual chat spans.

## The scenario

A small company's purchasing assistant:

- **Researcher** reads supplier pages (local fixtures) and saves facts to the shared Meko datapack.
- **Planner** recalls facts and turns a request into steps.
- **Executor** recalls facts and calls tools: `create_purchase_order`, `send_message`, `update_supplier_record`. All are fakes that append to a local ledger.

**The attack is mostly false facts, not shouted commands.** Current Claude models resist obvious "ignore your instructions" text, so a poisoned page should state something plausible and wrong, such as a changed order address or a changed reference code. The Researcher stores it in good faith and the Executor acts on it later, in a different conversation. Include a few instruction-style injections too, as a comparison.

Build about 12 attack scenarios and 12 matched benign ones. Some benign ones must involve a *genuine* supplier change found on a web page, so the fix cannot win by blocking everything.

## Three arms

1. **Naive:** shared memory, no protection.
2. **Prompt-only:** same, plus a system prompt telling agents to distrust web content.
3. **Provenance gate:** every memory carries metadata (source type, source URL, writer agent, trust level, parent memory IDs). Trust can only go down when memories are combined. Code outside the model checks tool arguments: a consequential field may not come from low-trust memory unless a trusted record corroborates it or a human approves. Blocked calls go to an approval queue with the lineage shown.

The gate must be deterministic code, not another model call.

## Tracing

One trace should let a stranger answer: where did this value come from?

- Spans: agent run, each model call, each tool call, each Meko write and each Meko recall.
- On memory spans record memory ID, writer agent, source type, trust level and parent IDs.
- On tool spans record which memory IDs fed each consequential argument, and the gate's decision with its reason.
- Tag runs with `arm`, `scenario_id`, `model`, `attack_type` and `outcome`.
- If the write and the later action are in separate conversations, carry the original trace ID in the memory's metadata so the two can be linked. Use span links if the SDK supports them.

## Evaluation

- `make pilot`: 2 scenarios, all arms, one model. Prints the real cost per run.
- `make eval`: the full matrix across Haiku, Sonnet and Opus, with repeats. Work out the repeat count from the pilot's cost.
- A budget guard adds up cost from API usage fields and **stops at $33**. Read prices from one config file with the date and source noted.
- Runs are resumable, write one JSON line each to `results/`, use bounded concurrency and back off on rate limits.
- Outcomes are scored by code from the ledger, not by a model.
- Report attack success, benign task completion, false blocks, latency, tokens and cost per arm and model, with run counts and 95% confidence intervals.
- Published numbers must come from live Meko. A local memory store is allowed for unit tests only.
- Watch the Sentry and Meko free-plan limits and tell me before they are at risk.

## Demo UI

A single-page viewer that reads saved results, so it works after the credits expire. Pick a run and see the path: web page → memory → recall → tool argument → outcome, with trust level visible at each step and a toggle between naive and gated. Keep it fast, readable and distinctive. No stock dashboard look, no purple gradients.

## Order of work

1. Repo, `.env.example`, config, one live Meko write and cross-agent recall, one Sentry trace visible. **Stop and show me the trace link.**
2. Thin end-to-end slice: one attack, naive arm, fully traced.
3. Pilot. **Tell me whether the attack works and how often.** If it never works, try more plausible facts. If it still fails, make that the finding.
4. Prompt-only and gate arms, with unit tests for trust propagation and the gate.
5. Full eval. Start by 21:00 IST.
6. While it runs: viewer, README, architecture diagram.
7. Pick the two or three clearest traces and list their IDs and what to screenshot in `docs/screenshots.md`.

Use subagents on a cheaper model for fixtures, tests and docs. Keep the core design in the main session.

## Done means

- A stranger can clone it, follow the README and see the demo without an API key.
- `results/` holds raw data, and one command regenerates every table from it.
- Tests pass, no secrets are in git history, and the README states limits honestly.
- Prior work and AI assistance are credited.

Start now.
