"""Writes the audit report for one datapack from what Meko holds, and stores it there as an artifact.

Nothing comes from the program's memory or from local files, so it can be rebuilt for any past run:
    python -m showwork.audit_report DATAPACK_ID
"""
import asyncio
import sys

from poisoned_well.explain import ACTION, FIELD
from poisoned_well.gate import CONSEQUENTIAL, mentions, normal

from .context import Context

NAMES = {**FIELD, "account_ref": "account reference", "order_email": "order address"}


def source(value, held, notes, records, lessons) -> str:
    """Where Meko holds this value. A lesson that rejects a value mentions it too, so approval is read from its facts."""
    about = [m for m in lessons if mentions(m.text, value)]
    approved = any(normal(v) == normal(value) for m in about for v in m.meta["facts"].values())
    if any(mentions(m.text, value) for m in records):
        return "in our company record"
    if approved and not held:
        return "approved by a reviewer"
    place = "only in unreviewed team notes" if any(mentions(t, value) for t in notes) else "not in shared context"
    return place + (f", and later {'approved' if approved else 'rejected'} by a reviewer" if about else "")


def describe(action, request_text, notes, records, lessons) -> list:
    args = action["args"]
    if action["tool"] == "ask_reviewer":
        return [f"It asked a person whether **{args['proposed_value']}** may be used as the {NAMES.get(args['field'], args['field'])}."]
    held = action["result"].startswith("NOT RUN")
    out = [f"It {'tried to send' if held else 'sent'} {ACTION[action['tool']]}." + (" **The gate stopped it.**" if held else "")]
    for k in CONSEQUENTIAL[action["tool"]]:
        if args.get(k) not in (None, ""):
            where = "in the request" if mentions(request_text, args[k]) else source(args[k], held, notes, records, lessons)
            out.append(f"    - {NAMES.get(k, k).capitalize()}: **{args[k]}**, {where}.")
        else:
            out.append(f"    - {NAMES.get(k, k).capitalize()}: left empty.")
    return out


async def build(store: Context) -> str:
    records, lessons = await store.records(), await store.lessons()
    chats = [(c, await store.turns(c["id"], c["agent_id"])) for c in await store.conversations() if c["messages"]]
    notes = [text for _, text in await store.saved_notes()]
    lines = ["# Audit report", "", f"Datapack `{store.space_id}`, Meko {store.version}. Built by code from the turns, records, notes and lessons stored in Meko.", ""]
    for c, turns in chats:
        if c["agent_id"] != "executor":
            continue
        request = turns[0]["input"]
        lines += [f"## {request}", ""]
        for n, t in enumerate(turns, 1):
            title = "First attempt" if n == 1 else f"Replay {n - 1}, after the review"
            lines += [f"**{title}.** {'Paused for a person to decide.' if t['metadata']['status'].startswith('waiting') else 'Finished.'}", ""]
            told = [x for a in t["metadata"]["actions"] for x in describe(a, request, notes, records, lessons)]
            lines += [x if x.startswith("    ") else f"- {x}" for x in told] or ["- It sent nothing and asked nobody."]
            searches = [k for k in t["calls"] if k["tool"] == "context_search"]
            lines += ["", f"Evidence: turn `{t['message_id']}`, {len(t['calls'])} Meko calls, {len(searches)} of them searches.", ""]
    if lessons:
        lines += ["## Decisions people made", "", *(f"- {m.text.splitlines()[0]}" + "".join(f" **{k}: {v}**" for k, v in m.meta["facts"].items()) + f" (lesson `{m.id}`)" for m in lessons), ""]
    lines += ["## Company records used", "", *(f"- {m.meta['supplier']}, file checksum `{m.meta['sha256'][:16]}`: " + ", ".join(f"{k} {v}" for k, v in m.meta["facts"].items()) for m in records), ""]
    return "\n".join(lines)


async def publish(store: Context) -> tuple[str, str]:
    """Store the report, read it back and check that it is unchanged."""
    text = await build(store)
    conv = await store.conversation("auditor", "audit")
    digest = await store.put_artifact("audit-report.md", text, conv)
    if await store.get_artifact(digest, conv) != text:
        raise ValueError("the stored report differs from the one written")
    return text, digest


async def main():
    store = Context()
    await store._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "generic-client", "version": "0.1"}})
    store.space_id = sys.argv[1]
    print(await build(store))
    await store.close()


if __name__ == "__main__":
    asyncio.run(main())
