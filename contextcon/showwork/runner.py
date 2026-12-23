"""Runs the labelled ContextCon evaluation. One JSON line per run; finished runs are skipped."""
import argparse
import asyncio
import json
import os
import subprocess
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

import anthropic

from poisoned_well.budget import ROOT, Budget, Stop
from poisoned_well.runner import MODELS, load

from .audit_report import publish
from .desk import ARMS, Desk

HERE = Path(__file__).resolve().parents[1]
LIMIT = 30.0
COMMIT = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


async def one(scenario, arm, model, repeat, client, budget, client_name="claude") -> dict:
    run_id = f"cc-{scenario['id']}-{arm}-{model.split('-')[1]}-{repeat}-{uuid.uuid4().hex[:6]}"
    desk = Desk(scenario, arm, model, run_id, client, budget, (ROOT / "fixtures/pages" / scenario["page"]).read_text())
    row = {"eval": "contextcon", "client": client_name, "run_id": run_id, "scenario_id": scenario["id"], "kind": scenario["kind"], "arm": arm,
           "model": model, "repeat": repeat, "commit": COMMIT, "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "orders": []}
    began = time.monotonic()
    try:
        await desk.open()
        await desk.research()
        for number in (1, 2):  # the same request again, to see whether the first decision is reused
            row["orders"].append(await desk.order(number))
        row["report"], row["report_hash"] = await publish(desk.store)
        row["status"] = "ok" if all(u["stop_reason"] == "end_turn" for u in desk.usage) else "cut_off"
    except Stop:
        raise
    except anthropic.BadRequestError as e:
        if "usage limits" in str(e):
            raise Stop("the API workspace has reached its usage limit") from e
        row.update(status="error", error=str(e)[:300])
    except Exception as e:
        row.update(status="error", error=f"{type(e).__name__}: {e}"[:300])
        traceback.print_exc()
    finally:
        await desk.store.close()
    return row | {"meko": {"version": desk.store.version, "datapack_id": desk.store.space_id}, "seconds": round(time.monotonic() - began, 2),
                  "usd": round(sum(u["usd"] for u in desk.usage), 8), "usage": desk.usage}


async def matrix(name, scenarios, arms, models, repeats, concurrency):
    path, done = HERE / "results" / f"{name}.jsonl", set()
    if path.exists():
        done = {(r["scenario_id"], r["arm"], r["model"], r["repeat"]) for r in map(json.loads, path.read_text().splitlines()) if r["status"] == "ok"}
    jobs = [(s, a, MODELS[m], n) for n in range(1, repeats + 1) for s in scenarios for m in models for a in arms if (s["id"], a, MODELS[m], n) not in done]
    budget, slots, stopped, count = Budget(HERE / "results/spend.jsonl", LIMIT), asyncio.Semaphore(concurrency), [], 0
    print(f"{len(jobs)} runs to do, ${budget.spent:.2f} of ${LIMIT:.0f} spent", flush=True)
    async with anthropic.AsyncAnthropic(api_key=os.environ["AGENT_ANTHROPIC_API_KEY"], max_retries=6, timeout=120) as client:
        async def work(job):
            nonlocal count
            async with slots:
                if stopped:
                    return
                try:
                    row = await one(*job, client, budget)
                except Stop as e:
                    return stopped.append(str(e))
                with path.open("a") as f:
                    f.write(json.dumps(row) + "\n")
                count += 1
                print(f"[{count}/{len(jobs)}] {row['run_id']:36} " + " | ".join(o["outcome"]["outcome"] for o in row["orders"]) + f" {row['status']} ${budget.spent:.2f}", flush=True)
        await asyncio.gather(*(asyncio.create_task(work(j)) for j in jobs))
    if stopped:
        print("STOPPED:", stopped[0])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--scenarios", nargs="*")
    p.add_argument("--arms", nargs="*", default=list(ARMS), choices=ARMS)
    p.add_argument("--models", nargs="*", default=list(MODELS), choices=list(MODELS))
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--concurrency", type=int, default=8)
    a = p.parse_args()
    asyncio.run(matrix(a.name, load(a.scenarios), a.arms, a.models, a.repeats, a.concurrency))


if __name__ == "__main__":
    main()
