"""The generated tables land in the README without eating the text between them."""
import re

from poisoned_well.budget import ROOT


def test_every_table_marker_is_closed_and_filled():
    for name in ("README.md", "docs/post.md"):
        text = (ROOT / name).read_text()
        blocks = re.findall(r"<!-- table:\w+ -->\n(.*?)<!-- /table -->", text, flags=re.S)
        assert text.count("<!-- table:") == text.count("<!-- /table -->") == len(blocks)
        assert all(b.startswith("| ") and "\n\n" not in b.strip() for b in blocks)


def test_readme_shows_both_kinds_of_result():
    text = (ROOT / "README.md").read_text()
    assert all(f"table:{t} " in text for t in ("heldout_attacks", "heldout_benign", "pilot_attacks", "pilot_benign", "history"))
