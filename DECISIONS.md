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
