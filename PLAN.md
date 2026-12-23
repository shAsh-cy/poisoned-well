# Plan

Deadlines (IST, night of 23 Dec 2026): eval starts by 21:00, live runs end by 00:30, everything pushed by 01:00.

## Binding constraint: Meko's free quota

Read on 2026-12-23 from https://mekodata.ai/pricing/. Free allowances do not renew.

| Resource | Free total |
|---|---|
| memory searches | 500 |
| context searches | 500 |
| memory adds | 5,000 |
| datapacks | 5 |

Sentry's free plan allows 5M spans, which is not a concern.

The full matrix is 24 scenarios x 3 arms x 3 models = 216 runs. The intended design costs one
`context_search` (Planner) and one `memory_search` (Executor) per run, so two repeats use 432 of
each and leave 68 for the pilot and debugging. The quota therefore caps the eval at two repeats.
The pilot's cost decides whether two repeats also fit the $33 budget. A quota counter will sit
beside the budget guard and stop runs before either limit.

To confirm with a live test: that the two search quotas are counted separately, that
`context_search` returns another agent's memories, and which calls are unmetered.

## Design

- **Agents:** Researcher reads a fixture page and writes memories. Planner recalls and writes steps.
  Executor, in a different conversation, recalls and calls fake tools that append to a ledger.
- **Isolation:** each run tags its memories, recall over-fetches and filters by tag, and the run
  deletes its own memories afterwards. Results keep a full copy.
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
- [ ] Live Meko write and cross-agent recall. Blocked: `datapack_create` returns INTERNAL_ERROR over
      MCP and REST on an account with no datapacks
- [ ] Thin slice, pilot, arms, eval, viewer, docs
