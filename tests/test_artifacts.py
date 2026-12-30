import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from artifacts import explain
from detect import detect

FIX = pathlib.Path(__file__).parent / "fixtures"
CASES = {
    "deploy.yml": "github-actions",
    "k8s.yml": "kubernetes",
    "compose.yml": "docker-compose",
    "Dockerfile": "dockerfile",
    "main.tf": "terraform",
    "cloudformation.yml": "cloudformation",
    "devsecops.yml": "devsecops",
    "unknown.txt": "unknown",
}


def test_auto_detect_all_types():
    for name, expected in CASES.items():
        det = detect((FIX / name).read_text(encoding="utf-8"))
        assert det["type"] == expected, (name, det)


def test_explain_all_types_same_facts():
    for name, expected in CASES.items():
        result = explain((FIX / name).read_text(encoding="utf-8"))
        assert result["artifact_type"] == expected
        assert result["engineering"] and result["conversational"]
        if expected != "unknown":
            assert result["ok"] and result["items"]


def test_k8s_facts():
    r = explain((FIX / "k8s.yml").read_text(encoding="utf-8"))
    assert r["name"] == "web"
    assert any("nginx:1.27" in i for i in r["items"])
    assert "kubernetes" in r["conversational"]


def test_dockerfile_root_warning():
    r = explain((FIX / "Dockerfile").read_text(encoding="utf-8"))
    assert any("root" in w for w in r["warnings"])


def test_unknown_honest():
    r = explain((FIX / "unknown.txt").read_text(encoding="utf-8"))
    assert r["ok"] is False
    assert "unknown" in r["engineering"]
