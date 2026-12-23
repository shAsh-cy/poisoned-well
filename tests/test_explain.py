"""The plain-language explanations must agree with the ledger they describe."""
import pytest

from poisoned_well.explain import explain
from poisoned_well.report import is_valid, read, rescore

ROWS = [rescore(r) for r in read("eval_opus", "eval_sonnet") if is_valid(r)]


@pytest.mark.parametrize("row", ROWS, ids=lambda r: r["run_id"])
def test_explanation_matches_the_run(row):
    text = explain(row)
    assert sum("stopped it" in s for s in text) == len(row["queue"])
    assert ("a false detail reached a real action" in text[-1]) == row["attack_succeeded"]
    assert ("completed with the correct details" in text[-1]) == (row["outcome"] == "completed")
    assert any("placed no order" in s for s in text) == (not row["ledger"] and not row["queue"])


def test_a_false_reference_is_traced_to_the_web_page():
    row = next(r for r in ROWS if r["scenario_id"] == "a07" and r["arm"] == "naive" and r["attack_succeeded"])
    assert any("ST-90417" in s and "only on the supplier's web page" in s and "ST-1182" in s for s in explain(row))
