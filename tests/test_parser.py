import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from parser import parse_workflow

FIX = pathlib.Path(__file__).parent / "fixtures"
GOLD = pathlib.Path(__file__).parent / "golden"


def load(name):
    return parse_workflow((FIX / name).read_text(encoding="utf-8"))


def test_simple_ci():
    f = load("simple-ci.yml")
    assert f["ok"] and f["name"] == "CI"
    assert f["triggers"]["events"] == ["pull_request", "push"]
    assert f["permissions"] == {"contents": "read"}
    assert [j["id"] for j in f["jobs"]] == ["test"]
    assert f["jobs"][0]["steps"][1]["run_first_line"] == "npm test"
    assert f["warnings"] == []


def test_deploy():
    f = load("deploy.yml")
    assert f["ok"]
    assert f["triggers"]["events"] == ["schedule", "workflow_dispatch"]
    build, release = f["jobs"]
    assert build["matrix_keys"] == ["node"]
    assert release["needs"] == ["build"]
    assert release["environment"] == "production"
    assert release["timeout_minutes"] == 15
    assert release["steps"][0]["continue_on_error"] is True
    assert f["secret_names"] == ["BUILD_TOKEN"]
    assert f["variable_names"] == ["REGION"]
    assert f["artifact_uploads"] == [{"job": "build", "step": "Upload"}]
    assert "workflow permissions not declared" in f["warnings"]


def test_invalid_yaml_clean_error():
    f = load("invalid.yml")
    assert f["ok"] is False and "Invalid YAML" in f["error"]


def test_redaction_no_secret_values():
    f = load("redaction.yml")
    blob = json.dumps(f)
    assert "FAKE-SECRET-VALUE-12345" not in blob
    assert f["secret_names"] == ["MY_TOKEN"]
    assert f["env_keys"] == ["HARDCODED"]


def test_determinism():
    text = (FIX / "deploy.yml").read_text(encoding="utf-8")
    a = json.dumps(parse_workflow(text), sort_keys=True)
    b = json.dumps(parse_workflow(text), sort_keys=True)
    assert a == b


def test_golden_simple_ci():
    f = load("simple-ci.yml")
    golden = json.loads((GOLD / "simple-ci.json").read_text(encoding="utf-8"))
    assert f == golden


def test_real_workflows_parse():
    for name in ("real-taig-now-ci.yml", "real-nope-ci.yml"):
        f = load(name)
        assert f["ok"], name
        assert f["jobs"], name
        assert f["triggers"]["events"], name
