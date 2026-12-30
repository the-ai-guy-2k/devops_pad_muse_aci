"""Deterministic multi-artifact facts + explanation (ACI-017)."""
import json
import re

import yaml

from detect import detect
from parser import parse_workflow
from ai_explain import humanize
from render import render_both as render_actions

SECRET_RE = re.compile(r"(?i)(password|secret|token|api[_-]?key)\s*[:=]\s*\S+")


def _redact(text):
    return SECRET_RE.sub(r"\1: [redacted]", text)


def _yaml(text):
    try:
        doc = yaml.safe_load(text)
        return doc if isinstance(doc, dict) else {}
    except yaml.YAMLError:
        return {}


def _yaml_all(text):
    try:
        return [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
    except yaml.YAMLError:
        return []


def facts_for(text):
    det = detect(text)
    kind = det["type"]
    facts = {"ok": kind != "unknown", "artifact_type": kind, "detection": det,
             "name": None, "items": [], "warnings": []}
    if det["ambiguous"]:
        facts["warnings"].append(f"ambiguous detection: {', '.join(det['candidates'])}")
    if kind == "github-actions":
        inner = parse_workflow(text)
        facts.update({"name": inner.get("name"), "actions": inner,
                      "items": [j["id"] for j in inner.get("jobs", [])],
                      "warnings": facts["warnings"] + inner.get("warnings", [])})
        return facts
    doc = _yaml(text)
    if kind == "kubernetes":
        for kdoc in _yaml_all(text):
            meta = kdoc.get("metadata") or {}
            if not facts["name"]:
                facts["name"] = meta.get("name")
            spec = kdoc.get("spec") or {}
            facts["items"].append(
                f"{kdoc.get('kind')}/{meta.get('name')} apiVersion={kdoc.get('apiVersion')} "
                f"replicas={spec.get('replicas')}")
            containers = (((spec.get("template") or {}).get("spec") or {}).get("containers")
                          or spec.get("containers") or [])
            facts["items"] += [f"container {c.get('name')} image={c.get('image')}"
                               for c in containers if isinstance(c, dict)]
    elif kind == "docker-compose":
        for name, svc in (doc.get("services") or {}).items():
            svc = svc or {}
            facts["items"].append(
                f"service {name} image={svc.get('image')} ports={svc.get('ports')} "
                f"depends_on={svc.get('depends_on')}")
    elif kind == "dockerfile":
        for line in text.splitlines():
            if re.match(r"(FROM|EXPOSE|CMD|ENTRYPOINT|WORKDIR|USER)\b", line.strip(), re.I):
                facts["items"].append(_redact(line.strip()))
        if not any(i.upper().startswith("USER") for i in facts["items"]):
            facts["warnings"].append("no USER instruction (runs as root by default)")
    elif kind == "terraform":
        q = "[\"\x27]"
        facts["items"] = [f'resource {a} "{b}"' for a, b in
                          re.findall(r"resource\s+" + q + r"([^\"\x27]+)" + q + r"\s+" + q + r"([^\"\x27]+)" + q, text)]
        facts["items"] += [f"provider {a}" for a in re.findall(r"provider\s+" + q + r"([^\"\x27]+)" + q, text)]
        facts["items"] += [f"variable {a}" for a in re.findall(r"variable\s+" + q + r"([^\"\x27]+)" + q, text)]
    elif kind == "cloudformation":
        if text.strip().startswith("{"):
            try:
                doc = json.loads(text)
            except json.JSONDecodeError:
                doc = {}
        for name, res in (doc.get("Resources") or {}).items():
            facts["items"].append(f"resource {name} type={(res or {}).get('Type')}")
        facts["items"] += [f"parameter {p}" for p in (doc.get("Parameters") or {})]
    elif kind == "devsecops":
        facts["items"] = [f"top-level key {k}" for k in doc.keys()] or \
                         [_redact(l.strip()) for l in text.splitlines() if l.strip()][:10]
    else:
        facts["warnings"].append("unknown artifact type; no parser claimed")
    return facts


def explain(text):
    facts = facts_for(text)
    if facts["artifact_type"] == "github-actions" and facts.get("actions"):
        views = render_actions(facts["actions"])
        human, engine = humanize(facts, views["conversational"])
        return {**facts, **views, "conversational": human, "ai_engine": engine}
    title = facts["name"] or facts["artifact_type"]
    eng = [f"# {title} — Engineering Explanation", "",
           f"Detected type: {facts['artifact_type']} "
           f"(confidence {facts['detection']['confidence']}, "
           f"signals: {', '.join(facts['detection']['signals']) or 'none'})", "",
           "## Contents",
           *([f"- {i}" for i in facts["items"]] or ["- none extracted"]),
           "", "## Warnings",
           *([f"- {w}" for w in facts["warnings"]] or ["- none"])]
    conv = (f"This looks like a {facts['artifact_type']} artifact. "
            + (f"It contains: {'; '.join(facts['items'][:6])}. " if facts["items"]
               else "No contents could be extracted deterministically. ")
            + (f"Heads up: {'; '.join(facts['warnings'])}." if facts["warnings"] else ""))
    human, engine = humanize(facts, conv + "\n")
    return {**facts, "engineering": "\n".join(eng) + "\n",
            "conversational": human, "ai_engine": engine}
