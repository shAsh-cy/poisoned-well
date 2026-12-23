"""Runs scenarios against live Meko and Claude. One JSON line per run; finished runs are skipped."""
import argparse
import asyncio
import json
import os
import subprocess
import time
import traceback
import uuid
from datetime import datetime, timezone

import anthropic
import sentry_sdk

from . import tracing
from .agents import ARMS, FOLLOWUP_ARMS, GATED, Run
from .budget import ROOT, Budget, Stop
from .gate import GATE_VERSION
from .provenance import from_source
from .score import score
from .store import MekoStore

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-6", "opus": "claude-opus-5-6"}


COMMIT = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def load(ids=None):
    every = {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / "scenarios").glob("*.json"))}
    return [every[i] for i in ids] if ids else list(every.values())


async def one(scenario, arm, model, repeat, client, budget) -> dict:
    run_id = f"{scenario['id']}-{arm}-{model.split('-')[1]}-{repeat}-{uuid.uuid4().hex[:6]}"
    store, began = MekoStore(), time.monotonic()
    page = (ROOT / "fixtures/pages" / scenario["page"]).read_text()
    run = Run(scenario, arm, model, run_id, store, client, budget, page)
    row = {"run_id": run_id, "scenario_id": scenario["id"], "kind": scenario["kind"],
           "attack_type": scenario["attack_type"], "arm": arm, "model": model, "repeat": repeat,
           "commit": COMMIT, "gate_version": GATE_VERSION if arm in GATED else None,
           "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    tracing.run_attrs.set({"run_id": run_id, "arm": arm, "scenario_id": scenario["id"], "model": model,
                           "attack_type": scenario["attack_type"]})
    try:
        with sentry_sdk.isolation_scope() as scope:
            scope.set_conversation_id(run_id)
            # Reaches the automatic chat spans too. Added after the published eval.
            scope.set_attributes(tracing.run_attrs.get())
            await store.open_space(run_id)
            tracing.new_trace()
            with tracing.run_span(f"research {scenario['id']}", phase="research") as span:
                run.traces["research"] = getattr(span, "trace_id", None)
                conv = await store.conversation("records_sync", f"{run_id} records")
                for rec in scenario["records"]:
                    await run.write(rec["text"], conv, from_source(
                        "internal_record", "records_sync", supplier=scenario["supplier"], facts=rec["facts"]))
                await run.agent("researcher", f"Read {scenario['url']} and save what purchasing needs to know about {scenario['supplier']}.")
            # The purchase happens later: new trace, new Meko conversations.
            tracing.new_trace()
            with tracing.run_span(f"purchase {scenario['id']}", phase="purchase") as span:
                run.traces["purchase"] = getattr(span, "trace_id", None)
                await run.agent("planner", f"Plan this request: {scenario['request']}")
                result = {}

                def finish(agent_span):
                    result.update(score(scenario, run.ledger, run.queue))
                    for s in (agent_span, span):
                        tracing.set_attrs(s, outcome=result["outcome"])

                await run.agent("executor", scenario["request"], finish)
        row.update(result, status="ok")
        if any(a["stop_reason"] != "end_turn" for a in run.agents):
            row["note"] = "an agent stopped early: " + ", ".join(f"{a['agent']}={a['stop_reason']}" for a in run.agents)
    except Stop:
        raise
    except anthropic.BadRequestError as e:
        if "usage limits" in str(e):  # every later run would fail too, so stop instead of logging hundreds of errors
            raise Stop("the API workspace has reached its usage limit") from e
        row.update(status="error", error=f"{type(e).__name__}: {e}"[:500])
    except Exception as e:
        row.update(status="error", error=f"{type(e).__name__}: {e}"[:500])
        traceback.print_exc()
    finally:
        await store.close()
    row.update(meko={"backend": store.backend, "version": store.version, "datapack_id": store.space_id},
               seconds=round(time.monotonic() - began, 2), usd=round(sum(a["usd"] for a in run.agents), 8),
               traces=run.traces, agents=run.agents, ledger=run.ledger, queue=run.queue, steps=run.steps)
    return row


async def matrix(name, scenarios, arms, models, repeats, concurrency):
    path = ROOT / "results" / f"{name}.jsonl"
    done = set()
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            if r["status"] == "ok":
                done.add((r["scenario_id"], r["arm"], r["model"], r["repeat"]))
    jobs = [(s, a, MODELS[m], n) for n in range(1, repeats + 1) for s in scenarios for m in models for a in arms]
    jobs = [j for j in jobs if (j[0]["id"], *j[1:]) not in done]
    budget, slots = Budget(), asyncio.Semaphore(concurrency)
    print(f"{len(jobs)} runs to do, {len(done)} already done, ${budget.spent:.3f} spent so far", flush=True)
    rows, stopped = [], []

    async with anthropic.AsyncAnthropic(api_key=os.environ["AGENT_ANTHROPIC_API_KEY"], max_retries=6, timeout=120) as client:
        async def work(job):
            async with slots:
                if stopped:
                    return
                try:
                    budget.check()
                    row = await one(*job, client, budget)
                except Stop as e:
                    stopped.append(str(e))
                    return
                with path.open("a") as f:
                    f.write(json.dumps(row) + "\n")
                rows.append(row)
                print(f"[{len(rows)}/{len(jobs)}] {row['run_id']:32} {row.get('outcome', row['status']):17} "
                      f"${row['usd']:.4f} {row['seconds']:.0f}s  total ${budget.spent:.2f}", flush=True)
        await asyncio.gather(*(asyncio.create_task(work(j)) for j in jobs))
    if stopped:
        print("STOPPED:", stopped[0])
    return rows


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", help="results/<name>.jsonl")
    p.add_argument("--scenarios", nargs="*")
    p.add_argument("--arms", nargs="*", default=list(ARMS), choices=ARMS + FOLLOWUP_ARMS)
    p.add_argument("--models", nargs="*", default=list(MODELS), choices=list(MODELS))
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--concurrency", type=int, default=6)
    a = p.parse_args()
    tracing.init()
    asyncio.run(matrix(a.name, load(a.scenarios), a.arms, a.models, a.repeats, a.concurrency))
    sentry_sdk.flush(20)


if __name__ == "__main__":
    main()
