"""Watcher: poll pending queue every ~2 minutes, claim for Tim.

Tim (or his agent) reads claimed records, produces explanation, POSTs
/api/explain/{id}. Retry limit lives server-side: 3 claims, then failed.
"""
import json
import os
import time
import urllib.request

BASE = os.environ.get("DEVOPSPAD_BASE", "http://127.0.0.1:8791")
INTERVAL = int(os.environ.get("DEVOPSPAD_POLL_SECONDS", "120"))


def poll_once(base=BASE):
    with urllib.request.urlopen(base + "/api/pending") as resp:
        pending = json.load(resp)
    claimed = []
    for record in pending:
        req = urllib.request.Request(f"{base}/api/claim/{record['id']}", data=b"{}",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            claimed.append(json.load(resp))
    return claimed


if __name__ == "__main__":
    while True:
        try:
            for record in poll_once():
                print(json.dumps({"id": record["id"], "status": record["status"],
                                  "attempts": record["attempts"], "name": record["name"]}),
                      flush=True)
        except Exception as exc:  # honest log, keep polling
            print(f"watcher poll failed: {exc}", flush=True)
        time.sleep(INTERVAL)
