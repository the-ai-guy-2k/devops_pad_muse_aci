"""Ollama human explanation from parser facts (Tee test, no spend).

Guardrails: facts-only prompt, temp 0.1, validator, deterministic fallback.
Pending Tim records are never touched by this path.
"""
import json
import os
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "45"))


def humanize(facts, deterministic):
    if os.environ.get("DEVOPSPAD_AI", "ollama") != "ollama" or not facts.get("ok"):
        return deterministic, "deterministic"
    items = facts.get("items") or []
    prompt = (
        "Explain this DevOps artifact to its operator like a helpful teammate, "
        "warm plain words, 3-5 short sentences. Rules: use ONLY the verified "
        "facts below; do not invent resources, ports, regions or behavior; "
        "if a fact is not listed, do not claim it; no secret values; "
        "end with one plain sentence on what to watch.\n"
        f"Artifact type: {facts.get('artifact_type')}\n"
        f"Name: {facts.get('name')}\n"
        "Verified contents:\n" + "\n".join(f"- {i}" for i in items[:12]) + "\n"
        f"Warnings: {'; '.join(facts.get('warnings') or []) or 'none'}\n"
        "Explanation:")
    try:
        req = urllib.request.Request(
            OLLAMA_URL + "/api/generate",
            data=json.dumps({"model": OLLAMA_MODEL, "prompt": prompt,
                             "stream": False,
                             "options": {"temperature": 0.1, "num_predict": 220}}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            text = json.load(resp).get("response", "").strip()
    except Exception:
        return deterministic, "deterministic-fallback"
    if not (40 <= len(text) <= 1400) or "secrets." in text or "BEGIN" in text:
        return deterministic, "deterministic-fallback"
    return text + "\n", f"ollama:{OLLAMA_MODEL}"
