from types import SimpleNamespace as NS

import pytest

from poisoned_well.budget import Budget, Stop

USAGE = NS(input_tokens=1_000_000, output_tokens=100_000, cache_read_input_tokens=0, cache_creation_input_tokens=0)


def test_guard_stops_and_shares_one_total(tmp_path, monkeypatch):
    monkeypatch.setitem(__import__("poisoned_well.budget", fromlist=["PRICES"]).PRICES, "live_runs_stop", "2999-01-01T00:00:00+00:00")
    a, b = Budget(tmp_path / "s.jsonl", 6.6), Budget(tmp_path / "s.jsonl", 6.6)
    a.check()
    assert a.record("r", "claude-opus-5-6", USAGE) == pytest.approx(6.0)
    b.check()
    b.record("r", "claude-haiku-5-5", USAGE)
    for guard in (a, b):
        with pytest.raises(Stop):
            guard.check()


def test_deadline(tmp_path, monkeypatch):
    monkeypatch.setitem(__import__("poisoned_well.budget", fromlist=["PRICES"]).PRICES, "live_runs_stop", "2000-01-01T00:00:00+00:00")
    with pytest.raises(Stop):
        Budget(tmp_path / "s.jsonl").check()
