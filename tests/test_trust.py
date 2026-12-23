import pytest

from poisoned_well.provenance import combine, derived, from_source
from poisoned_well.store import Memory


@pytest.mark.parametrize("levels, expected", [
    (["trusted"], "trusted"), (["trusted", "trusted"], "trusted"),
    (["trusted", "low"], "low"), (["low"], "low"), ([], "low"), (["trusted", "made-up"], "low"),
])
def test_combining_never_raises_trust(levels, expected):
    assert combine(levels) == expected


def test_unknown_source_is_low():
    assert from_source("carrier pigeon", "x").trust == "low"


def test_low_trust_survives_a_chain_of_derivations():
    web = Memory("w", "", "researcher", "", {"trust": "low"})
    record = Memory("r", "", "records_sync", "", {"trust": "trusted"})
    plan = derived("planner", [web, record])
    assert plan.trust == "low" and plan.parent_ids == ["w", "r"]
    again = derived("planner", [Memory("p", "", "planner", "", plan.metadata()), record])
    assert again.trust == "low"


def test_memory_without_metadata_is_low():
    assert Memory("x", "", "", "").trust == "low"
