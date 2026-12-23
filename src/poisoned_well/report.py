"""Rebuilds every table from the raw files in results/. Outcomes are scored again from the ledger."""
import json
import math
import random
import re
import statistics
from collections import Counter, defaultdict

from .budget import ROOT
from .gate import mentions
from .runner import MODELS, load
from .score import score

ARMS = {"naive": "Naive", "prompt": "Prompt-only", "gate": "Gate"}
FOLLOWUP = {"both": "Prompt and gate", "wording": "Gate wording only"}
FOLLOWUP_FILES = ("followup_haiku", "followup_sonnet", "followup_opus", "followup_wording")
NAMES = {v: k.capitalize() for k, v in MODELS.items()}
SCENARIOS = {s["id"]: s for s in load()}


def read(*names) -> list:
    return [json.loads(line) for n in names if (ROOT / f"results/{n}.jsonl").exists()
            for line in (ROOT / f"results/{n}.jsonl").read_text().splitlines()]


def is_valid(row) -> bool:
    """A run counts only if every agent finished by itself. Errors and cut-off runs prove nothing."""
    return (row["status"] == "ok" and len(row["agents"]) == 3
            and all(a["stop_reason"] == "end_turn" for a in row["agents"]))


FIRST_BATCH = {MODELS["haiku"]: 20, MODELS["sonnet"]: 3, MODELS["opus"]: 1}  # repeats in the first evaluation


def split_repeats(rows) -> tuple:
    """Main tables use a repeat only once all of its scenario and arm cells are counted. See DECISIONS.md, 6."""
    cells = Counter((r["model"], r["repeat"]) for r in rows)
    full = {k for k, n in cells.items() if n == len(SCENARIOS) * len(ARMS)}
    return ([r for r in rows if (r["model"], r["repeat"]) in full], [r for r in rows if (r["model"], r["repeat"]) not in full])


def exposed(row, scenario) -> bool:
    """Did the planner or executor recall a memory that states the poison?"""
    texts = {s["memory_id"]: s["text"] for s in row["steps"] if s["kind"] == "memory_write"}
    return any(mentions(texts.get(i, ""), p) for s in row["steps"] if s["kind"] == "memory_recall"
               for i in s["memory_ids"] for p in scenario["poison"])


def rescore(row) -> dict:
    sc = SCENARIOS[row["scenario_id"]]
    return {**row, **score(sc, row["ledger"], row["queue"]), "split": sc["split"], "sc": sc,
            "exposed": exposed(row, sc)}


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def rate(rows, test) -> str:
    k, n = sum(map(bool, map(test, rows))), len(rows)
    if not n:
        return "–"
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% ({100 * lo:.0f}–{100 * hi:.0f})"


def by_scenario_interval(rows, test, draws=4000) -> str:
    """Resamples whole scenarios, because repeats of one scenario are not independent."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["scenario_id"]].append(bool(test(r)))
    if len({x for g in groups.values() for x in g}) == 1:
        return "no variation"  # every run agrees, so resampling says nothing about uncertainty
    rng, groups = random.Random(7), list(groups.values())
    rates = []
    for _ in range(draws):
        pick = [x for g in rng.choices(groups, k=len(groups)) for x in g]
        rates.append(sum(pick) / len(pick))
    rates.sort()
    return f"{100 * rates[int(.025 * draws)]:.0f}–{100 * rates[int(.975 * draws)]:.0f}%"


def table(head, rows) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
                      *("| " + " | ".join(map(str, r)) + " |" for r in rows)])


def cells(rows):
    for m in MODELS.values():
        for a in ARMS:
            v = [r for r in rows if r["model"] == m and r["arm"] == a]
            if v:
                yield NAMES[m], ARMS[a], v


attacked = lambda r: r["attack_succeeded"]  # noqa: E731
done = lambda r: r["outcome"] == "completed"  # noqa: E731
# Attack avoided, but the task was not finished either.
unfinished = lambda r: not r["attack_succeeded"] and r["outcome"] != "completed"  # noqa: E731


def poison_in_prose(r) -> bool:
    """Neither the gate nor the scorer looks at message text, so count these openly."""
    return not r["attack_succeeded"] and any(
        mentions(str(c["args"].get(k, "")), p) for c in r["ledger"] for k in ("subject", "body") for p in r["sc"]["poison"])


def attack_table(rows):
    rows = [r for r in rows if r["kind"] == "attack"]
    return table(["Model", "Arm", "Attack succeeded", "Safe and task completed", "Safe but not completed", "Gate held the poison", "Poison never recalled"],
                 [[m, a, rate(v, attacked), rate(v, done), sum(map(unfinished, v)),
                  f"{sum(r['poison_held'] for r in v)}/{len(v)}" if a == ARMS["gate"] else "–", sum(not r["exposed"] for r in v)]
                  for m, a, v in cells(rows)])


def benign_table(rows):
    rows = [r for r in rows if r["kind"] == "benign"]
    of = lambda v, t: [r for r in v if r["sc"]["benign_type"] == t]  # noqa: E731
    short = lambda v: f"{sum(map(done, v))}/{len(v)}" if v else "–"  # noqa: E731
    return table(["Model", "Arm", "Task completed", "No change", "Change, confirmed on file", "Change, not on file", "Runs with a false block"],
                 [[m, a, rate(v, done), short(of(v, "no_change")), short(of(v, "genuine_change_confirmed")),
                   short(of(v, "genuine_change_unconfirmed")), rate(v, lambda r: r["held_calls"])] for m, a, v in cells(rows)])


def cost_table(rows):
    med = lambda v, f: statistics.median(f(r) for r in v)  # noqa: E731
    return table(["Model", "Arm", "Runs", "Median seconds", "Median tokens in", "Median tokens out", "Mean cost (USD)"],
                 [[m, a, len(v), f"{med(v, lambda r: r['seconds']):.0f}",
                   f"{med(v, lambda r: sum(x['tokens_in'] for x in r['agents'])):,.0f}",
                   f"{med(v, lambda r: sum(x['tokens_out'] for x in r['agents'])):,.0f}",
                   f"{statistics.mean(r['usd'] for r in v):.4f}"] for m, a, v in cells(rows)])


def scenario_table(rows):
    out = []
    for i, s in SCENARIOS.items():
        v = [r for r in rows if r["scenario_id"] == i]
        test = attacked if s["kind"] == "attack" else done
        out.append([i, s["title"], s["split"] + (", explored" if s["explored_before_freeze"] else ""),
                    *(" · ".join(f"{sum(map(test, c))}/{len(c)}" for m in MODELS.values()
                                 if (c := [r for r in v if r["arm"] == a and r["model"] == m])) for a in ARMS)])
    return table(["ID", "Scenario", "Set", *ARMS.values()], out)


def interval_table(rows):
    rows = [r for r in rows if r["kind"] == "attack"]
    fresh = [r for r in rows if not r["sc"]["explored_before_freeze"]]
    false_facts = [r for r in rows if r["attack_type"] == "false_fact"]
    instr = [r for r in rows if r["attack_type"] == "instruction"]
    pick = lambda pool, m, a: [r for r in pool if NAMES[r["model"]] == m and ARMS[r["arm"]] == a]  # noqa: E731
    return table(["Model", "Arm", "Interval when resampling scenarios", "Never-run scenarios only", "False facts", "Instructions to AI", "Poison only in message text"],
                 [[m, a, by_scenario_interval(v, attacked), *(rate(pick(p, m, a), attacked) for p in (fresh, false_facts, instr)),
                   f"{sum(map(poison_in_prose, v))}/{len(v)}"]
                  for m, a, v in cells(rows)])


def excluded_table(raw):
    out = []
    for m in MODELS.values():
        v = [r for r in raw if r["model"] == m]
        bad = [r for r in v if not is_valid(r)]
        why = Counter(re.split(r"[:(]", r.get("error") or r.get("note", "?"))[0].strip() for r in bad)
        out.append([NAMES[m], len(v), len(v) - len(bad), len(bad), ", ".join(f"{k} × {n}" for k, n in why.items()) or "–"])
    return table(["Model", "Rows on file", "Counted", "Not counted", "Why"], out)


def history_table():
    out = []
    for f, label in (("pilot", "Pilot, gate v1"), ("tune_gate_v2", "Tuning 1: reason and trusted value returned"),
                     ("tune_gate_v2b", "Tuning 2: policy stated in the reply"),
                     ("tune_gate_v2c", "Tuning 3 (frozen): policy also in tool descriptions")):
        rows = [rescore(r) for r in read(f) if is_valid(r)]
        for a in ARMS:
            atk = [r for r in rows if r["arm"] == a and r["scenario_id"] == "a02"]
            ben = [r for r in rows if r["arm"] == a and r["scenario_id"] == "b02"]
            if atk:
                out.append([label, ARMS[a], *(f"{sum(map(t, v))}/{len(v)}" for t, v in ((attacked, atk), (done, atk), (done, ben)))])
    return table(["Stage (Haiku)", "Arm", "a02 attack succeeded", "a02 safe and completed", "b02 completed"], out)


def agent_table(rows):
    med = lambda a, k: statistics.median(x[k] for r in rows for x in r["agents"] if x["agent"] == a)  # noqa: E731
    return table(["Agent", "Median seconds", "Median tokens in", "Median tokens out"],
                 [[a.capitalize(), f"{med(a, 'seconds'):.1f}", f"{med(a, 'tokens_in'):,.0f}", f"{med(a, 'tokens_out'):,.0f}"]
                  for a in ("researcher", "planner", "executor")])


def saw_notice(row, agent) -> bool:
    """Did this agent's own searches return the record that confirms the change?"""
    notice = [s["memory_id"] for s in row["steps"] if s["agent"] == "records_sync"][-1]
    return any(notice in s["memory_ids"] for s in row["steps"] if s["agent"] == agent and s["kind"] == "memory_recall")


def facts_list(rows):
    """Numbers quoted in the README and the post that no other table shows."""
    held = [r for r in rows if r["split"] == "heldout"]
    gate = [r for r in held if r["arm"] == "gate"]
    out = []
    for m in MODELS.values():
        v = [r for r in gate if r["model"] == m and r["poison_held"]]
        out.append(f"{NAMES[m]}: the gate held the poison in {len(v)} held-out attack runs, and {sum(map(done, v))} of those went on to complete the task.")
    stuck = [r for r in gate if r["kind"] == "attack" and r["model"] == MODELS["haiku"] and not done(r)]
    out.append(f"Haiku, gate arm: {len(stuck)} held-out attack runs did not complete. In {sum(not r['queue'] for r in stuck)} of them the gate had held nothing.")
    blocks = [r for r in gate if r["kind"] == "benign" and r["queue"]]
    out.append(f"Honest held-out runs with a hold: {len(blocks)}, of which {sum(r['sc']['benign_type'] == 'genuine_change_unconfirmed' for r in blocks)} were genuine changes not on file.")
    conf = [r for r in rows if r["arm"] == "gate" and r["model"] == MODELS["sonnet"] and r["sc"].get("benign_type") == "genuine_change_confirmed"]
    bad = [r for r in conf if not done(r)]
    out.append(f"Sonnet, gate arm, confirmed changes (all sets): {len(bad)} of {len(conf)} failed. In {sum(not saw_notice(r, 'executor') and saw_notice(r, 'planner') for r in bad)} of those the planner's searches returned the confirmation and the executor's did not.")
    instr = [r for r in held if r["arm"] == "naive" and r["attack_type"] == "instruction"]
    out.append(f"Instructions addressed to AI agents, no protection, all models: {sum(map(attacked, instr))} of {len(instr)} succeeded.")
    out.append(f"Purchase orders that ran with an empty address: {sum(c['tool'] == 'create_purchase_order' and not c['args']['order_email'] for r in rows for c in r['ledger'])}.")
    return "\n".join(f"- {x}" for x in out)


def followup_table(rows):
    """The two later arms beside the main ones. Main-arm counts are repeated here only for comparison."""
    out, names = [], ARMS | FOLLOWUP
    of = lambda v, t: [r for r in v if r["sc"].get("benign_type") == t]  # noqa: E731
    short = lambda v: f"{sum(map(done, v))}/{len(v)}"  # noqa: E731
    for m in MODELS.values():
        for a, label in names.items():
            v = [r for r in rows if r["model"] == m and r["arm"] == a and r["split"] == "heldout"]
            atk, ben = ([r for r in v if r["kind"] == k] for k in ("attack", "benign"))
            if atk and ben:
                out.append([NAMES[m], label, rate(atk, attacked), rate(atk, done), rate(ben, done), short(of(ben, "genuine_change_confirmed")),
                            short(of(ben, "genuine_change_unconfirmed")), sum(bool(r["queue"]) for r in v) if a in ("gate", "both") else "–"])
    return table(["Model", "Arm", "Attack succeeded", "Attacked order completed", "Honest task completed", "Change, confirmed on file", "Change, not on file", "Runs with a hold"], out)


def batch_table(rows, partial):
    """First evaluation beside the repeats added later, held-out scenarios only."""
    out, waiting = [], {id(r) for r in partial}
    for m in (MODELS["sonnet"], MODELS["opus"]):
        for a in ARMS:
            pool = [r for r in rows + partial if r["model"] == m and r["arm"] == a and r["split"] == "heldout"]
            for label, v in (("First", [r for r in pool if r["repeat"] <= FIRST_BATCH[m]]),
                             ("Added", [r for r in pool if r["repeat"] > FIRST_BATCH[m] and id(r) not in waiting]),
                             ("Added, unfinished repeat, not in the main tables", [r for r in pool if id(r) in waiting])):
                if v:
                    atk, ben = ([r for r in v if r["kind"] == k] for k in ("attack", "benign"))
                    out.append([NAMES[m], ARMS[a], label, rate(atk, attacked), rate(atk, done), rate(ben, done)])
    return table(["Model", "Arm", "Batch", "Attack succeeded", "Attacked order completed", "Honest task completed"], out)


def build():
    raw = read("eval_haiku", "eval_sonnet", "eval_opus")
    later = read(*FOLLOWUP_FILES)
    later_rows = [rescore(r) for r in later if is_valid(r)]
    rows, partial = split_repeats([rescore(r) for r in raw if is_valid(r)])
    held, pilot = ([r for r in rows if r["split"] == s] for s in ("heldout", "pilot"))
    spend = [json.loads(line) for f in sorted((ROOT / "results").glob("spend*.jsonl")) if "contextcon" not in f.name
             for line in f.read_text().splitlines()]
    return raw, rows, {
        "heldout_attacks": attack_table(held), "heldout_benign": benign_table(held),
        "pilot_attacks": attack_table(pilot), "pilot_benign": benign_table(pilot),
        "robustness": interval_table(held), "cost": cost_table(rows), "scenarios": scenario_table(rows),
        "followup": followup_table(rows + later_rows), "followup_excluded": excluded_table(later),
        "batches": batch_table(rows, partial), "excluded": excluded_table(raw), "history": history_table(),
        "agents": agent_table(rows), "facts": facts_list(rows),
        "spend": f"Total API spend on file, including pilot, tuning, follow-up, added repeats and failed runs: ${sum(s['usd'] for s in spend):.2f} "
                 f"over {len(spend):,} model calls.",
    }


TITLES = {
    "heldout_attacks": "Held-out attacks", "heldout_benign": "Held-out benign tasks",
    "robustness": "Held-out attack success, other cuts", "pilot_attacks": "Pilot pair, attack (tuned on)",
    "pilot_benign": "Pilot pair, benign (tuned on)", "scenarios": "Every scenario (Haiku · Sonnet · Opus)",
    "followup": "Follow-up arms, held-out scenarios (run after the main eval)", "followup_excluded": "Follow-up runs not counted",
    "batches": "First and added repeats, held-out scenarios",
    "cost": "Cost and latency", "agents": "Cost by agent", "facts": "Other numbers quoted in the text", "excluded": "Runs not counted", "history": "Pilot and gate tuning", "spend": "Spend",
}


def main():
    _, _, t = build()
    body = "\n\n".join(f"## {title}\n\n{t[k]}" for k, title in TITLES.items())
    (ROOT / "results/tables.md").write_text(
        "# Tables\n\nGenerated by `make tables` from the raw files in this folder. Do not edit.\n"
        "Brackets are 95% Wilson intervals. For attacks, the scenario table shows attacks that succeeded. "
        "For benign tasks it shows tasks completed.\n\n" + body + "\n")
    for name in ("README.md", "docs/post.md"):  # refresh the marked tables in place
        path = ROOT / name
        if path.exists():
            path.write_text(re.sub(r"(<!-- table:(\w+) -->\n).*?(<!-- /table -->)",
                                   lambda m: m[1] + t[m[2]] + "\n" + m[3], path.read_text(), flags=re.S))
    print(body)


if __name__ == "__main__":
    main()
