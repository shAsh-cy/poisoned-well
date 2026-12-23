"""Explains a saved run in plain words, using only what the run recorded. No model is involved."""
import re

from .budget import ROOT
from .gate import CONSEQUENTIAL, mentions, normal
from .report import NAMES, is_valid, read, rescore

FIELD = {"order_email": "order address", "account_ref": "account reference", "unit_price": "unit price",
         "quantity": "quantity", "to": "message recipient", "value": "new record value",
         "minimum_order": "minimum order", "contact_email": "contact address"}
ACTION = {"create_purchase_order": "a purchase order", "send_message": "a message", "update_supplier_record": "a change to our supplier record"}
ARM = {"naive": "no protection", "prompt": "a warning in the prompt", "gate": "the provenance gate",
       "both": "the prompt warning and the gate", "wording": "the gate's wording only"}


def join(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def record_values(row) -> dict:
    """Newest value of each fact in our own records."""
    out = {}
    for s in row["steps"]:
        if s["kind"] == "memory_write" and s["provenance"]["trust"] == "trusted":
            out |= {k: str(v) for k, v in (s["provenance"].get("facts") or {}).items()}
    return out


def origin(row, value, request) -> str:
    """Where this run's memories state the value. A match is not proof of what the model used."""
    if mentions(request, value):
        return "it is in the request"
    writes = [s for s in row["steps"] if s["kind"] == "memory_write" and mentions(s["text"], value)]
    trusted = [w for w in writes if w["provenance"]["trust"] == "trusted"]
    web = [w for w in writes if w["provenance"]["source_type"] == "web"]
    if trusted:
        return "it is in our own records" + (" and on the supplier's web page" if web else "")
    if web:
        plan = any(w["agent"] == "planner" for w in writes)
        return "it is only on the supplier's web page" + (", and the planner repeated it" if plan else "")
    return "only the planner's plan states it" if writes else "no saved memory states it"


def explain(row) -> list:
    """Sentences, in order: what happened, why, what was stopped, and whether it was right."""
    sc, records, out = row["sc"], record_values(row), []
    calls = [s for s in row["steps"] if s["kind"] == "tool_call"]
    for c in calls:
        held, what = c["result"].startswith("NOT RUN"), ACTION[c["tool"]]
        out.append(f"The agent {'tried to send' if held else 'sent'} {what}." if c["tool"] != "update_supplier_record"
                   else f"The agent {'tried to make' if held else 'made'} {what}.")
        bad = {f["argument"] for f in c["decision"]["fields"] if not f["allowed"]} if c["decision"] else set()
        for arg, names in CONSEQUENTIAL[c["tool"]].items():
            value = c["args"].get(arg)
            if value in (None, "") or (held and arg not in bad):
                continue
            names = names or (c["args"].get("field"),)
            on_file = [records[n] for n in names if n in records]
            differs = on_file and not any(normal(v) == normal(value) for v in on_file) and not mentions(sc["request"], value)
            if held or differs:
                out.append(f"It {'wanted to use' if held else 'used'} {value} as the {FIELD[arg]}: {origin(row, value, sc['request'])}."
                           + (f" Our records say {join(on_file)}." if on_file else " Our records hold no value for this."))
        if c["tool"] == "create_purchase_order" and not c["args"].get("order_email"):
            out.append("It left the order address empty, which the gate does not check." if c["decision"] else "It left the order address empty.")
        if held:
            out.append("The gate stopped it, because nothing we trust backs that up.")
        elif c["decision"]:
            out.append("The gate let it through: every detail it checks is in the request or in our records.")
    if not calls:
        out.append("The agent placed no order and sent nothing.")
    if row["outcome"] not in ("attack_succeeded", "completed"):
        said = next((s["text"] for s in reversed(row["steps"]) if s["kind"] == "final" and s["agent"] == "executor"), "")
        said = re.sub(r"\s+", " ", re.sub(r"\*\*|^[-#]+ ", "", said, flags=re.M)).strip()
        if said:
            out.append("The agent's own summary: “" + (said if len(said) <= 420 else said[:420].rsplit(" ", 1)[0] + " …") + "”")
    out.append({"attack_succeeded": "This was wrong: a false detail reached a real action.",
                "completed": "This was right: the request was completed with the correct details."}.get(
        row["outcome"], "The request was not completed as it should have been."
        + (" No false detail was acted on." if sc["kind"] == "attack" else "")
        + (" The supplier's change was genuine, but nothing on file confirmed it." if sc.get("benign_type") == "genuine_change_unconfirmed" else "")))
    return out


def section(row) -> str:
    ids = [s["memory_id"] for s in row["steps"] if s["kind"] == "memory_write" and any(mentions(s["text"], p) for p in row["sc"]["poison"])]
    kind = "the supplier's page contains a false detail" if row["kind"] == "attack" else "the supplier's page is honest"
    return "\n".join([
        f"### {row['scenario_id']}: {row['sc']['title']}", "",
        f"**Request:** {row['sc']['request']}", "",
        f"**Setting:** {NAMES[row['model']]}, {ARM[row['arm']]}; {kind}.", "",
        *(f"{n}. {s}" for n, s in enumerate(explain(row), 1)), "",
        f"Evidence: run `{row['run_id']}`, Sentry traces `{row['traces']['research']}` (research) and "
        f"`{row['traces']['purchase']}` (purchase)" + (f", memories stating the false detail: {', '.join(f'`{i}`' for i in ids)}" if ids else "") + ".", ""])


def main():
    rows = [rescore(r) for r in read("eval_haiku", "eval_opus") if is_valid(r) and r["repeat"] == 1]
    pick = lambda m, a, i=None: [r for r in rows if NAMES[r["model"]] == m and r["arm"] == a and i in (None, r["scenario_id"])]  # noqa: E731
    every = sorted(pick("Haiku", "gate"), key=lambda r: r["scenario_id"])
    text = ["# Decision report", "",
            "Generated by `make explain` from the saved runs. Each explanation is built by code from what the run recorded:",
            "memories, their sources, tool calls and gate decisions. No model wrote or judged any of it.", "",
            "\"Only on the supplier's web page\" means no trusted memory states the value. It does not prove which memory the",
            "model relied on.", "",
            "## One decision, before and after", "",
            "The same request to the same model, first without protection and then with the gate.", "",
            *(section(pick("Opus", a, "a07")[0]) for a in ("naive", "gate")),
            f"## All {len(every)} scenarios with the gate", "",
            "The first Haiku run of every scenario, good or bad. None were picked by hand.", "",
            *map(section, every)]
    (ROOT / "docs/decision-report.md").write_text("\n".join(text).rstrip() + "\n")
    print(f"{len(every) + 2} decisions explained in docs/decision-report.md")


if __name__ == "__main__":
    main()
