"""Adds up real cost from API usage fields and refuses to start work past the limit or deadline."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRICES = json.loads((ROOT / "config/prices.json").read_text())
SPEND = ROOT / "results" / os.environ.get("SPEND_FILE", "spend.jsonl")


class Stop(RuntimeError):
    pass


def cost(model: str, usage) -> float:
    p = PRICES["models"][model]
    return (
        usage.input_tokens * p["input"]
        + (usage.cache_creation_input_tokens or 0) * p["cache_write_5m"]
        + (usage.cache_read_input_tokens or 0) * p["cache_read"]
        + usage.output_tokens * p["output"]
    ) / 1e6


class Budget:
    """Every API call is logged, including those of runs that later fail."""

    def __init__(self, path: Path = SPEND, limit: float | None = None):
        self.path = path
        self.limit = limit or PRICES["budgets_usd"].get(path.name, PRICES["budget_stop_usd"])

    @property
    def spent(self) -> float:
        """Read from the file each time, so several processes share one total."""
        if not self.path.exists():
            return 0.0
        return sum(json.loads(line)["usd"] for line in self.path.read_text().splitlines() if line)

    def check(self):
        # A small reserve covers calls already in flight.
        if self.spent >= self.limit - 0.5:
            raise Stop(f"budget: ${self.spent:.2f} spent, limit ${self.limit:.2f}")
        if datetime.now(timezone.utc) >= datetime.fromisoformat(PRICES["live_runs_stop"]):
            raise Stop("deadline for live runs has passed")

    def record(self, run_id: str, model: str, usage) -> float:
        usd = cost(model, usage)
        self.path.parent.mkdir(exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"run_id": run_id, "model": model, "in": usage.input_tokens,
                                "out": usage.output_tokens, "usd": round(usd, 8)}) + "\n")
        return usd
