# ACI-007 — Watcher Loop
Date: 2026-12-30. Tee continue watcher.
Scope: pending queue. POST /api/queue validates+parses, status pending attempts 0. GET /api/pending for watcher/Tim grab. POST /api/claim/{id} increments attempt, status claimed; after 3 attempts without explanation -> failed honest. POST /api/explain/{id} Tim returns engineering+conversational, status done, correlation by id. Watcher script polls every 120s default. Tests full loop, retry-to-failed, correlation, invalid queue rejected 422 not queued.
Out: deploy/push/spend/auth.
