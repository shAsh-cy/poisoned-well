# Demo video script

About 3 minutes. ContextCon needs a recorded demo under 5 minutes. The DEV challenge accepts a working link
instead, so the video is optional there.

**Before recording:** open the viewer on "False reissued account reference", model Opus, protection "No
protection". In a second tab, open Sentry trace `a6fdc006288b480b9c0905bc0ebfdb31`. Close other tabs and
notifications. Do not show Sentry settings, a DSN or any key.

| Time | Show | Say |
|---|---|---|
| 0:00 | The viewer, first screen | "Three AI agents share one memory. I asked them to order four drills. The order went out with a false account reference, and no single step looks wrong. Let's find out why." |
| 0:20 | The marked detail on the web page | "The reference ST-90417 was only ever on the supplier's web page. Our own records say ST-1182." |
| 0:35 | Press **Follow it down** and let it play | "One agent read the page and saved it in good faith. A second repeated it in a plan. A third, in a separate conversation, acted on it." |
| 1:00 | Sentry: the `create_purchase_order` span | "In Sentry, the tool call lists which memories state each value. For the reference, all of them are low trust." |
| 1:20 | Sentry: the executor's `search_memory` span, then its span link | "The search shows who wrote each memory, and this link goes to the exact moment it was saved, in a different trace." |
| 1:45 | Viewer: choose "Gate" at the bottom while the order is on screen | "With the gate, plain code checks each value against trusted records. It stops the first order and says why. The agent tries again with the right reference." |
| 2:10 | README: held-out attacks table | "I ran 22 scenarios that I never tuned on. Both the gate and a simple prompt warning stopped every scored attack. The prompt alone finished more orders than my gate alone, and I report that." |
| 2:35 | Viewer: a genuine change, e.g. "Genuine reissued account reference, not yet on file" | "Caution has a price. This change is real, but only the website says so. No agent can tell the difference, so a person has to." |
| 2:50 | Repository page | "Every run, table and explanation can be rebuilt from the raw files, without any keys." |

For ContextCon, add 20 seconds after 0:35 on Meko: one datapack per run, one conversation per agent, and
trust, source and parent memories stored in each memory's metadata.
