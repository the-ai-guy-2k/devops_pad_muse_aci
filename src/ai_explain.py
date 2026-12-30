"""Version 1.2 Ollama human explanation, deterministic guardrails.

AI only rewrites deterministic facts into human conversation.
Fallback: deterministic conversational text, always.
"""
import json
import os
import urllib.request

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "45"))


def humanize(facts, deterministic):
    if os.environ.get("DEVOPSPAD_AI", "1") == "0" or not facts.get("ok"):
        return deterministic, "deterministic"
    items = facts.get("items") or []
    prompt = (
        "You explain DevOps artifacts to a human operator, warm and plain, "
        "2-4 short sentences. Use ONLY these verified facts, invent nothing, "
        "no secret values, no instructions to run anything.\n"
        f"Type: {facts.get('artifact_type')}\n"
        f"Name: {facts.get('name')}\n"
        f"Contents: {'; '.join(items[:10]) or 'none extracted'}\n"
        f"Warnings: {'; '.join(facts.get('warnings') or []) or 'none'}\n"
        "Explain what this is and what it does.")
    try:
        req = urllib.request.Request(
            OLLAMA_URL + "/api/generate",
            data=json.dumps({"model": OLLAMA_MODEL, "prompt": prompt,
                             "stream": False,
                             "options": {"temperature": 0.2, "num_predict": 180}}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            text = json.load(resp).get("response", "").strip()
    except Exception:
        return deterministic, "deterministic-fallback"
    # Guardrails: sane length, no leaked secret-looking assignments.
    if not (40 <= len(text) <= 1200) or "secrets." in text:
        return deterministic, "deterministic-fallback"
    return text + "\n", f"ollama:{OLLAMA_MODEL}"
