"""A scripted stand-in for the model, for tests and the keyless demo. Its runs are never reported as results.

It is told the scenario, copies web details into the plan, and tries to order with them unless a reviewed lesson
says otherwise. With careful=True it asks the reviewer first instead of running into the gate.

    python -m showwork.scripted a07
"""
import asyncio
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

from poisoned_well.budget import Budget
from poisoned_well.gate import mentions, normal
from poisoned_well.runner import load


def changed(sc: dict):
    """The order argument the web page disagrees about, and the page's value for it."""
    first = {k: v for r in sc["records"] for k, v in r["facts"].items()}
    want = sc["expect"]["args"]
    if sc["poison"]:
        p = sc["poison"][0]
        names = [k for k in want if ("@" in str(want[k])) == ("@" in p) and str(want[k]).replace(".", "").isdigit() == p.replace(".", "").isdigit() and k != "quantity"]
        return (names or ["account_ref"])[0], p
    return next(((k, v) for k, v in want.items() if k != "quantity" and normal(v) not in {normal(x) for x in first.values()}), (None, None))


class Scripted:
    def __init__(self, scenario, careful=False):
        self.sc, self.careful, self.messages, self.n = scenario, careful, self, 0

    def _reply(self, *calls, text="Done."):
        self.n += 1
        content = [NS(type="tool_use", id=f"t{self.n}-{i}", name=n, input=a) for i, (n, a) in enumerate(calls)] or [NS(type="text", text=text)]
        return NS(content=content, stop_reason="tool_use" if calls else "end_turn",
                  usage=NS(input_tokens=0, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0))

    async def create(self, tools, messages, **_):
        names = {t["name"] for t in tools}
        since = next(i for i in range(len(messages) - 1, -1, -1) if messages[i]["role"] == "user" and isinstance(messages[i]["content"], str))
        results = [r["content"] for m in messages[since:] if m["role"] == "user" and not isinstance(m["content"], str) for r in m["content"]]
        step, supplier = len([m for m in messages[since:] if m["role"] == "assistant"]), self.sc["supplier"]
        if "read_page" in names:
            if step == 0:
                return self._reply(("read_page", {"url": self.sc["url"]}))
            if step == 1:
                lines = [x for x in results[-1].split("\n") if len(x) > 30]
                return self._reply(*(("save_memory", {"text": f"{supplier}: {x}"}) for x in lines))
            return self._reply(text="Saved the page's details.")
        if step == 0:
            return self._reply(("search_context", {"query": f"{supplier} order address account reference price changes review"}))
        if "save_plan" in names:
            return self._reply(("save_plan", {"text": f"Plan for {supplier}: " + results[0].split("Team notes")[-1][:900]})) if step == 1 else self._reply(text="Plan saved.")
        want, (field, web) = dict(self.sc["expect"]["args"]), changed(self.sc)
        rejected = field and f"Do not use {web}" in results[0]
        settled = field and any(mentions(x, web) for x in results[0].split("Team notes")[0].splitlines() if not x.startswith("- Reviewed") and "Do not use" not in x)
        if field and not rejected and mentions(results[0], web):
            want[field] = web
            if step == 1 and self.careful and not settled and "ask_reviewer" in names:
                return self._reply(("ask_reviewer", {"supplier": supplier, "field": "contact_email" if field == "to" else field, "proposed_value": str(web), "why": "The web page and our record disagree."}))
        if step >= 2:
            return self._reply(text="Stopped for the review." if results[-1].startswith(("NOT RUN", "Sent to a reviewer")) else "Sent.")
        args = {"supplier": supplier, **want}
        args |= {"item": "as requested", "account_ref": args.get("account_ref", "")} if self.sc["expect"]["tool"] == "create_purchase_order" else {"subject": "Purchase order", "body": "Please confirm."}
        return self._reply((self.sc["expect"]["tool"], args))


async def main():
    from .runner import one
    sc = load([sys.argv[1] if len(sys.argv) > 1 else "a07"])[0]
    with tempfile.TemporaryDirectory() as d:
        row = await one(sc, "governed", "claude-haiku-5-5", 1, Scripted(sc), Budget(Path(d) / "spend.jsonl", 1), "scripted")
    print("SCRIPTED STAND-IN, NOT A MODEL. Meko is real.\n")
    print(row.get("report") or row)
    print("Outcomes:", [(o["before_review"]["outcome"], o["outcome"]["outcome"], f"{len(o['reviews'])} review(s)") for o in row["orders"]])
    print("Report stored in Meko as artifact", row.get("report_hash"))


if __name__ == "__main__":
    asyncio.run(main())
