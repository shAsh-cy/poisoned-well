# Decisions

Choices made without the owner, on 23 December 2026, after they asked for the remaining work to be finished
without questions. Newest last.

## 1. Run a follow-up experiment with the money left under the guard

**Written and committed before any follow-up run.**

The README recommended using the prompt warning and the gate together, but nothing had tested that. It also
admitted that the gate arm mixes code with wording. Two extra arms address both:

| Arm | What it has | Runs |
|---|---|---|
| `both` | prompt warning, gate and the gate's tool wording | Haiku × 20, Sonnet × 3, Opus × 1, all 24 scenarios |
| `wording` | the gate's tool wording only, with no gate behind it | Haiku × 5, all 24 scenarios |

- The gate, prompts, scenarios and scorer stay as frozen. Only which arm gets which part is new.
- **Prediction:** `both` stops every scored attack and completes about as many attacked orders as the prompt
  alone (219 of 220 on Haiku), because the prompt settles the conflict before the gate is reached.
- **What would prove it wrong:** `both` completing clearly fewer attacked orders than the prompt alone, or any
  attack getting through.
- For `wording`, no prediction. If its attack rate is near the unprotected rate, the gate's zero comes from
  its code. If it is near zero, much of the credit belongs to the text.
- These arms were chosen after seeing the main results, so they are reported in their own table and never
  merged into the main ones.
- Estimated cost $8.10, with $8.26 usable under the $33 guard. `wording` runs last, so Haiku is what gets cut
  if money runs short, as the owner asked.

**Result (all 696 runs finished and counted):** the prediction held. `both` let no scored attack through on any
model and completed 219 of 220 held-out attacked orders on Haiku, 33 of 33 on Sonnet and 11 of 11 on Opus. The
gate held nothing in that arm, so it added no measurable protection. `wording` was attacked in 21 of 55 runs,
close to the unprotected rate, so the gate's zero comes from its code. The README no longer recommends the
combination as if the data proved it.

## 2. Aim the ContextCon entry at brief 07, "Show Your Work"

Its page asks for a plain-language "explain this decision" walkthrough and an audit report built from trace
data. Both were added, using code only. The report covers the first Haiku gate run of every scenario so that
nothing is picked by hand, plus one before-and-after pair on Opus that was picked because it is the clearest.

## 3. Retry Meko Cloud once

Creating a datapack failed again with the same server error. No more attempts were made.

## 4. Check every push on GitHub

A workflow runs the tests and the audit without keys, then checks that the committed tables, viewer data and
decision report match the raw results.

## 5. Left for the owner

Making the repository public, turning on GitHub Pages, choosing a licence, contacting organisers and publishing
the post. These are public or legal acts in the owner's name. Steps are in NEEDS-YOU.md.

# Second round, after the tag `sentry-v1`

## 6. Add repeats for Opus and Sonnet

**Written and committed before any added run.**

The owner asked for exactly **3 more Opus repeats and 5 more Sonnet repeats** of the three original arms, on all
24 scenarios. That takes Opus from 1 to 4 repeats and Sonnet from 3 to 8. It is 216 Opus runs and 360 Sonnet
runs, 576 in all.

- The gate, prompts, scenarios and scorer are the frozen ones. Only the budget guard's settings changed: these
  runs have their own $50 limit and their own spend file, `results/spend_repeats.jsonl`.
- All of it runs, whatever the results show. There is no early stop except the budget or the 00:30 IST deadline.
  If either stops the runs, the README will say which are missing.
- A run that errors or is cut off is kept on file, left out of the rates and run again, as before.
- The estimate is $42, from the earlier cost per run.
- The main tables will combine both batches. A separate table will show the first and added repeats side by
  side, and the README and the post will say that the repeats were added after the first results were seen.
- No prediction. The point is narrower intervals.

**Interrupted at 16:19 IST, before looking at any added result.** The API workspace reached its own usage limit
(separate from the key's limit) after 45 of the 576 added runs. The API says access returns on 1 January 2027
unless the limit is raised. The failed attempts are kept on file as errors and are not counted.

The rule for unfinished batches, set now: **a repeat enters the main tables only when all 72 of its runs (24
scenarios, three arms) have been counted.** Runs from unfinished repeats appear in a separate table, marked as
incomplete. A script checks for access every few minutes and resumes the runs if it returns before 00:30 IST.
The `ANTHROPIC_API_KEY` in this environment is not used, because the brief forbids it for agent runs.
