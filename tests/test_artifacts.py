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


def test_k8s_multi_doc():
    text = (FIX / "k8s.yml").read_text(encoding="utf-8") + """---
apiVersion: v1
kind: Service
metadata:
  name: web-svc
spec:
  ports: [{port: 80}]
"""
    assert detect(text)["type"] == "kubernetes"
    r = explain(text)
    assert any("Service/web-svc" in i for i in r["items"])
    assert any("Deployment/web" in i for i in r["items"])


def test_dockerfile_lowercase():
    text = "from python:3.12-slim\nworkdir /app\nexpose 8791\nuser app\ncmd [\"python\"]\n"
    assert detect(text)["type"] == "dockerfile"
    r = explain(text)
    assert any(i.lower().startswith("from") for i in r["items"])
    assert not any("root" in w for w in r["warnings"])


def test_devsecops_comment_not_structural():
    text = "# gitleaks should run here someday\nname: plain\nvalue: 1\n"
    assert detect(text)["type"] == "unknown"
    structural = "gitleaks:\n  fail: true\n"
    assert detect(structural)["type"] == "devsecops"


def test_terraform_single_quotes_extracted():
    text = "provider 'aws' {}\nresource 'aws_vpc' 'main' {}\n"
    r = explain(text)
    assert r["artifact_type"] == "terraform"
    assert any("aws_vpc" in i for i in r["items"])


def test_ai_fallback_deterministic(monkeypatch=None):
    import os
    os.environ["DEVOPSPAD_AI"] = "off"
    try:
        r = explain((FIX / "k8s.yml").read_text(encoding="utf-8"))
        assert r["ai_engine"] == "deterministic"
        assert "kubernetes" in r["conversational"]
    finally:
        os.environ.pop("DEVOPSPAD_AI", None)
