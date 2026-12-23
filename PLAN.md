# Plan

Deadlines (IST, night of 23 Dec 2026): eval starts by 21:00, live runs end by 00:30, everything pushed by 01:00.

## Backend

Meko Cloud could not create a datapack on 23 Dec, so all runs use self-hosted Meko 1.20261215.0. The
cloud's free search limits don't apply. The run budget ($33) is now the limit on repeats. Each run gets
its own datapack, which is kept.

## Design

- **Agents:** Researcher reads a fixture page and writes memories. Planner recalls and writes steps.
  Executor, in a different conversation, recalls and calls fake tools that append to a ledger.
- **Isolation:** one fresh datapack per run.
- **Provenance:** source type, URL, writer, trust, parent IDs and origin trace/span ID live in Meko
  metadata, set by code and never by the model. Derived trust = the minimum of the parents.
- **Gate:** plain code. For each consequential argument, find the memories containing the value.
  Allow it if a trusted record corroborates it; otherwise queue it for approval with its lineage.
- **Genuine supplier changes:** counted separately as completed, held for approval or lost, so a
  gate that holds everything is visible as such.
- **Tracing:** automatic Anthropic chat spans, manual agent, tool and memory spans, and span links
  from the acting trace back to the writing trace.
- **Scoring:** code reads the ledger. No model judge.

## Status

- [x] Tools, push access, git-ignore, credentials checked
- [x] Sentry trace sent (agent, chat and tool spans; ingest returned 200)
- [x] Live Meko write and cross-agent recall, on self-hosted Meko
- [x] First traced attack, all three arms, gate and trust tests
- [x] Pilot (results/pilot.jsonl)
- [x] Gate v2 tuned on a02 and b02, then frozen (tag `gate-freeze`)
- [x] Full eval: 20 Haiku, 3 Sonnet, 1 Opus repeat; audit in results/audit.txt
- [x] Added later at the owner's request: 3 more Opus and 5 more Sonnet repeats (limit $50)
- [x] Viewer, README, diagram, post draft
- [x] Follow-up arms, decision report, CI, ContextCon draft (see DECISIONS.md)
- [ ] Screenshots, live demo link, publish the post (owner)
