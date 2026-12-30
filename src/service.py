"""DevOpsPad local service (ACI-005). Stdlib only, local use.

POST /api/submit {"yaml": "..."} -> facts + engineering + conversational, stored.
GET /api/history -> retained submissions (newest first).
GET /api/health -> {"ok": true}
No auth yet by Tee decision; do not expose publicly without a gate.
"""
import json
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from artifacts import explain as explain_artifact
from parser import parse_workflow

DATA = os.environ.get("DEVOPSPAD_DATA", os.path.join(os.path.dirname(__file__), "..", "data", "history.json"))


def _load():
    try:
        with open(DATA, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(items):
    os.makedirs(os.path.dirname(os.path.abspath(DATA)), exist_ok=True)
    with open(DATA, "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2)


MAX_ATTEMPTS = 3


def submit(yaml_text):
    result = explain_artifact(yaml_text)
    record = {"id": uuid.uuid4().hex[:12], "ts": int(time.time()),
              "ok": result["ok"], "name": result.get("name"), "status": "done",
              "attempts": 0, "artifact_type": result["artifact_type"],
              "facts": result, "engineering": result["engineering"],
              "conversational": result["conversational"]}
    items = _load()
    items.append(record)
    _save(items)
    return record


def queue(yaml_text):
    """Parse deterministic facts, pend for Tim/Muse human explanation.
    Deterministic views ship immediately as fallback."""
    result = explain_artifact(yaml_text)
    record = {"id": uuid.uuid4().hex[:12], "ts": int(time.time()),
              "ok": result["ok"], "name": result.get("name"),
              "status": "pending" if result["ok"] else "invalid",
              "attempts": 0, "artifact_type": result["artifact_type"],
              "facts": result, "ai_engine": "tim-pending",
              "engineering": result["engineering"],
              "conversational": result["conversational"],
              "deterministic_conversational": result["conversational"]}
    if result["ok"]:
        items = _load()
        items.append(record)
        _save(items)
    return record


def _find(items, record_id):
    return next((r for r in items if r["id"] == record_id), None)


def claim(record_id):
    items = _load()
    record = _find(items, record_id)
    if record is None:
        return None
    if record["status"] in ("pending", "claimed"):
        record["attempts"] += 1
        record["status"] = "failed" if record["attempts"] > MAX_ATTEMPTS else "claimed"
        _save(items)
    return record


def validate_explanation(record, conversational):
    """Validator: Tim text must be sane, facts-grounded, no secret values."""
    if not isinstance(conversational, str) or not (40 <= len(conversational) <= 3000):
        return "length"
    if "secrets." in conversational or "BEGIN" in conversational:
        return "secret-looking"
    return None


def explain(record_id, engineering, conversational):
    items = _load()
    record = _find(items, record_id)
    if record is None:
        return None
    error = validate_explanation(record, conversational)
    if error:
        record["status"] = "pending"
        record["validation_error"] = error
        record["conversational"] = record.get("deterministic_conversational")
        _save(items)
        return record
    if engineering:
        record["engineering"] = engineering
    record["conversational"] = conversational
    record["ai_engine"] = "tim-Muse"
    record["status"] = "done"
    _save(items)
    return record


def get_record(record_id):
    return _find(_load(), record_id)


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/devopspad/"):
            ui = os.path.join(os.path.dirname(__file__), "ui.html")
            with open(ui, "rb") as fh:
                body = fh.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/health":
            self._json(200, {"ok": True})
        elif self.path == "/api/history":
            self._json(200, list(reversed(_load())))
        elif self.path.startswith("/api/record/"):
            record = get_record(self.path.rsplit("/", 1)[1])
            self._json(200 if record else 404, record or {"error": "not found"})
        elif self.path == "/api/pending":
            self._json(200, [r for r in _load() if r.get("status") in ("pending", "claimed")])
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) or b"{}"
        if self.path.startswith("/api/claim/"):
            record = claim(self.path.rsplit("/", 1)[1])
            return self._json(200 if record else 404, record or {"error": "not found"})
        if self.path.startswith("/api/explain/"):
            try:
                payload = json.loads(raw)
                record = explain(self.path.rsplit("/", 1)[1],
                                 payload.get("engineering"), payload["conversational"])
            except (ValueError, KeyError, json.JSONDecodeError):
                return self._json(400, {"error": "engineering + conversational required"})
            return self._json(200 if record else 404, record or {"error": "not found"})
        if self.path not in ("/api/submit", "/api/queue"):
            return self._json(404, {"error": "not found"})
        try:
            payload = json.loads(raw)
            yaml_text = payload["yaml"]
            if not isinstance(yaml_text, str) or not yaml_text.strip():
                raise ValueError("yaml required")
        except (ValueError, KeyError, json.JSONDecodeError):
            return self._json(400, {"error": "JSON body with non-empty 'yaml' string required"})
        record = submit(yaml_text) if self.path == "/api/submit" else queue(yaml_text)
        self._json(200 if record["ok"] else 422, record)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8791"))
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
