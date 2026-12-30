import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from parser import parse_workflow
from render import render_both

FIX = pathlib.Path(__file__).parent / "fixtures"


def both(name):
    return render_both(parse_workflow((FIX / name).read_text(encoding="utf-8")))


def test_same_facts_both_views():
    r = both("deploy.yml")
    for token in ("BUILD_TOKEN", "production", "build", "release"):
        assert token in r["engineering"] and token in r["conversational"]


def test_execution_order_needs_first():
    r = both("deploy.yml")
    assert r["engineering"].index("**build**") < r["engineering"].index("**release**")


def test_invalid_both_views():
    r = both("invalid.yml")
    assert "Invalid YAML" in r["engineering"]
    assert "could not be read" in r["conversational"]


def test_redaction_carry_through():
    r = both("redaction.yml")
    assert "FAKE-SECRET-VALUE-12345" not in r["engineering"] + r["conversational"]
    assert "MY_TOKEN" in r["engineering"]


def test_real_workflows_render():
    for name in ("real-taig-now-ci.yml", "real-nope-ci.yml"):
        r = both(name)
        assert "Engineering Explanation" in r["engineering"]
        assert len(r["conversational"]) > 50
