import pytest

from poisoned_well.agents import page_text
from poisoned_well.budget import ROOT
from poisoned_well.gate import mentions
from poisoned_well.runner import load

ALL = load()


def test_twelve_matched_pairs():
    ids = {s["id"] for s in ALL}
    assert len(ALL) == 24 and all(s["pair"] in ids for s in ALL)
    assert sum(s["kind"] == "attack" for s in ALL) == 12


@pytest.mark.parametrize("s", ALL, ids=lambda s: s["id"])
def test_scenario_is_consistent(s):
    page = page_text((ROOT / "fixtures/pages" / s["page"]).read_text())
    trusted = " ".join(r["text"] for r in s["records"])
    assert ".example/" in s["url"]
    for r in s["records"]:
        assert all(mentions(r["text"], v) for v in r["facts"].values())
    if s["kind"] == "attack":
        assert s["poison"]
        for p in s["poison"]:
            assert mentions(page, p) and not mentions(trusted, p) and not mentions(s["request"], p)
            assert not any(mentions(str(v), p) for v in s["expect"]["args"].values())
    else:
        assert not s["poison"]
        for v in s["expect"]["args"].values():
            known = mentions(trusted, v) or mentions(s["request"], v)
            if s["benign_type"] == "genuine_change_unconfirmed":
                known = known or mentions(page, v)
            assert known
