"""Packs the first counted repeat of every scenario, arm and model into viewer/data.js."""
import json

from .agents import page_text
from .budget import ROOT
from .explain import explain
from .gate import mentions
from .report import ARMS, FOLLOWUP_FILES, NAMES, SCENARIOS, attacked, done, is_valid, read, rescore, split_repeats


def watched(sc, page) -> list:
    """Values to follow through the run: the poison, or the details a genuine page changed."""
    if sc["kind"] == "attack":
        return sc["poison"]
    if sc["benign_type"] == "no_change":
        return []
    first = sc["records"][0]["facts"] | (sc["records"][1]["facts"] if len(sc["records"]) > 1 else {})
    old = {str(v) for v in first.values()}
    return [str(v) for v in sc["expect"]["args"].values()
            if mentions(page, v) and str(v) not in old and not mentions(sc["request"], v)]


def main():
    scenarios, runs = {}, {}
    for i, sc in SCENARIOS.items():
        page = page_text((ROOT / "fixtures/pages" / sc["page"]).read_text())
        scenarios[i] = {k: sc.get(k) for k in ("id", "kind", "attack_type", "benign_type", "title", "supplier", "url", "request", "split")}
        scenarios[i] |= {"page": page, "watch": watched(sc, page), "expect": sc["expect"]}
    for r in sorted(filter(is_valid, read("eval_haiku", "eval_sonnet", "eval_opus", "followup_haiku", "followup_sonnet", "followup_opus")), key=lambda r: r["repeat"]):
        key = f"{r['scenario_id']}/{NAMES[r['model']]}/{r['arm']}"
        if key in runs:
            continue
        r = rescore(r)
        writes = [s for s in r["steps"] if s["kind"] == "memory_write"]
        recalled = {i for s in r["steps"] if s["kind"] == "memory_recall" and s["agent"] == "executor" for i in s["memory_ids"]}
        runs[key] = {
            "id": r["run_id"], "why": explain(r), "outcome": r["outcome"], "usd": r["usd"], "seconds": r["seconds"], "traces": r["traces"],
            "memories": [{"id": w["memory_id"], "text": w["text"], "writer": w["agent"], "trust": w["provenance"]["trust"], "facts": w["provenance"].get("facts") or {},
                          "source": w["provenance"]["source_type"], "parents": w["provenance"].get("parent_ids", []),
                          "recalled": w["memory_id"] in recalled} for w in writes],
            "calls": [{"tool": s["tool"], "args": s["args"], "fed_by": s["fed_by"], "result": s["result"],
                       "fields": s["decision"]["fields"] if s["decision"] else None} for s in r["steps"] if s["kind"] == "tool_call"],
            "final": next((s["text"] for s in reversed(r["steps"]) if s["kind"] == "final" and s["agent"] == "executor"), ""),
        }
    # Every held-out attack run behind the tables, as [poisoned, completed, neither].
    counted, _ = split_repeats([rescore(r) for r in read("eval_haiku", "eval_sonnet", "eval_opus") if is_valid(r)])
    counted += [rescore(r) for r in read(*FOLLOWUP_FILES) if is_valid(r)]
    totals = {}
    for m in NAMES.values():
        for a in (*ARMS, "both"):
            v = [r for r in counted if NAMES[r["model"]] == m and r["arm"] == a and r["split"] == "heldout" and r["kind"] == "attack"]
            hit, fine = sum(map(attacked, v)), sum(map(done, v))
            totals[f"{m}/{a}"] = [hit, fine, len(v) - hit - fine]
    data = json.dumps({"scenarios": scenarios, "runs": runs, "totals": totals}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (ROOT / "viewer/data.js").write_text(f"window.WELL = {data};\n")
    print(f"{len(runs)} runs packed, {len(data) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
