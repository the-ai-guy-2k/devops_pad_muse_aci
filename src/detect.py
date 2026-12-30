"""Auto-detect DevOps artifact type, deterministic (ACI-016/017).

Returns type, confidence, signals. Ambiguous/unknown said plainly.
"""
import json
import re

import yaml

TYPES = ("github-actions", "kubernetes", "docker-compose", "dockerfile",
         "terraform", "cloudformation", "devsecops", "unknown")


def detect(text):
    signals = {t: [] for t in TYPES}
    stripped = text.strip()
    if re.search(r"(?m)^FROM\s+\S+", text):
        signals["dockerfile"].append("FROM instruction")
    if re.search(r"(?m)^\s*resource\s+\"[^\"]+\"\s+\"[^\"]+\"\s*\{", text):
        signals["terraform"].append("resource block")
    if re.search(r"(?m)^\s*(provider|terraform|variable|output|module)\s+\"?[^\"]*\"?\s*\{", text):
        signals["terraform"].append("terraform/provider/variable block")
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError:
        doc = None
    if isinstance(doc, dict):
        keys = set(doc.keys())
        if "AWSTemplateFormatVersion" in keys or (
                isinstance(doc.get("Resources"), dict) and
                any(isinstance(v, dict) and str(v.get("Type", "")).startswith("AWS::")
                    for v in doc["Resources"].values())):
            signals["cloudformation"].append("AWSTemplateFormatVersion/AWS:: resources")
        if "apiVersion" in keys and "kind" in keys:
            signals["kubernetes"].append(f"apiVersion+kind={doc.get('kind')}")
        if isinstance(doc.get("services"), dict) and doc["services"]:
            signals["docker-compose"].append("services map")
        on = doc.get("on", doc.get(True))
        if on is not None and isinstance(doc.get("jobs"), dict):
            signals["github-actions"].append("on+jobs")
        scanner_keys = {"trivy", "snyk", "semgrep", "gitleaks", "checkov",
                        "tfsec", "bandit", "dependabot", "codeql"}
        found = scanner_keys & {str(k).lower() for k in keys}
        if found or ".pre-commit-config" in text or "gitleaks" in text.lower():
            signals["devsecops"].append(f"scanner config {sorted(found) or ['gitleaks/pre-commit']}")
    if stripped.startswith("{"):
        try:
            jdoc = json.loads(stripped)
            if isinstance(jdoc, dict) and "AWSTemplateFormatVersion" in jdoc:
                signals["cloudformation"].append("JSON AWSTemplateFormatVersion")
        except json.JSONDecodeError:
            pass
    scored = sorted(((len(v), t) for t, v in signals.items() if v and t != "unknown"),
                    reverse=True)
    if not scored:
        return {"type": "unknown", "confidence": 0.0, "signals": [],
                "ambiguous": False, "candidates": []}
    top = scored[0][0]
    candidates = [t for score, t in scored if score == top]
    return {"type": candidates[0], "confidence": 0.95 if len(candidates) == 1 else 0.5,
            "signals": signals[candidates[0]], "ambiguous": len(candidates) > 1,
            "candidates": candidates}
