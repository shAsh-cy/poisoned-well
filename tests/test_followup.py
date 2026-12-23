"""The follow-up arms reuse the frozen parts and leave the three original arms alone."""
from poisoned_well.agents import DISTRUST, FOLLOWUP_ARMS, GATED, NOTED, TOOLS, WARNED, tools_for
from poisoned_well.gate import CONSEQUENTIAL, TOOL_NOTE


def test_original_arms_are_unchanged():
    assert [a in WARNED for a in ("naive", "prompt", "gate")] == [False, True, False]
    assert [a in GATED for a in ("naive", "prompt", "gate")] == [False, False, True]
    assert tools_for("executor", "naive") == tools_for("executor", "prompt") == TOOLS["executor"]


def test_both_has_the_warning_the_gate_and_its_wording():
    assert "both" in WARNED & GATED & NOTED and DISTRUST
    assert tools_for("executor", "both") == tools_for("executor", "gate")


def test_wording_has_only_the_wording():
    assert "wording" in NOTED and "wording" not in WARNED | GATED
    noted = {t["name"] for t in tools_for("executor", "wording") if t["description"].endswith(TOOL_NOTE)}
    assert noted == set(CONSEQUENTIAL)
    assert set(FOLLOWUP_ARMS) == {"both", "wording"}
