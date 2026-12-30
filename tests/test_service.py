import json
import os
import pathlib
import sys
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
import service

FIX = pathlib.Path(__file__).parent / "fixtures"


def _server():
    service.DATA = os.path.join(tempfile.mkdtemp(), "history.json")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), service.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _post(url, obj):
    req = urllib.request.Request(url, data=json.dumps(obj).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def test_submit_history_health():
    srv, base = _server()
    try:
        with urllib.request.urlopen(base + "/api/health") as resp:
            assert json.load(resp) == {"ok": True}
        code, rec = _post(base + "/api/submit",
                          {"yaml": (FIX / "deploy.yml").read_text(encoding="utf-8")})
        assert code == 200 and rec["ok"] and "BUILD_TOKEN" in rec["engineering"]
        code, bad = _post(base + "/api/submit",
                          {"yaml": (FIX / "invalid.yml").read_text(encoding="utf-8")})
        assert code == 422 and bad["ok"] is False
        with urllib.request.urlopen(base + "/api/history") as resp:
            history = json.load(resp)
        assert len(history) == 2 and history[0]["ok"] is False  # newest first, retained
    finally:
        srv.shutdown()


def test_submit_redaction_and_bad_body():
    srv, base = _server()
    try:
        code, rec = _post(base + "/api/submit",
                          {"yaml": (FIX / "redaction.yml").read_text(encoding="utf-8")})
        assert code == 200
        assert "FAKE-SECRET-VALUE-12345" not in json.dumps(rec)
        code, err = _post(base + "/api/submit", {"yaml": ""})
        assert code == 400
    finally:
        srv.shutdown()


def test_ui_page_served_with_toggle():
    srv, base = _server()
    try:
        with urllib.request.urlopen(base + "/devopspad/") as resp:
            html = resp.read().decode()
        assert "DevOpsPad" in html
        assert "Engineering" in html and "Conversational" in html
        assert "Explain workflow" in html
    finally:
        srv.shutdown()


def test_watcher_loop_correlation():
    import watcher
    srv, base = _server()
    try:
        code, rec = _post(base + "/api/queue",
                          {"yaml": (FIX / "deploy.yml").read_text(encoding="utf-8")})
        assert code == 200 and rec["status"] == "pending" and rec["attempts"] == 0
        claimed = watcher.poll_once(base)
        assert len(claimed) == 1 and claimed[0]["id"] == rec["id"]
        assert claimed[0]["status"] == "claimed" and claimed[0]["attempts"] == 1
        code, done = _post(base + f"/api/explain/{rec['id']}",
                           {"engineering": "ENG", "conversational": "CONV"})
        assert code == 200 and done["status"] == "done"
        assert done["engineering"] == "ENG" and done["conversational"] == "CONV"
        with urllib.request.urlopen(base + "/api/pending") as resp:
            assert json.load(resp) == []
    finally:
        srv.shutdown()


def test_retry_three_then_failed_and_invalid_not_queued():
    srv, base = _server()
    try:
        code, bad = _post(base + "/api/queue",
                          {"yaml": (FIX / "invalid.yml").read_text(encoding="utf-8")})
        assert code == 422 and bad["status"] == "invalid"
        code, rec = _post(base + "/api/queue",
                          {"yaml": (FIX / "simple-ci.yml").read_text(encoding="utf-8")})
        for expected in (1, 2, 3):
            code, claimed = _post(base + f"/api/claim/{rec['id']}", {})
            assert claimed["attempts"] == expected and claimed["status"] == "claimed"
        code, failed = _post(base + f"/api/claim/{rec['id']}", {})
        assert failed["status"] == "failed" and failed["attempts"] == 4
    finally:
        srv.shutdown()
