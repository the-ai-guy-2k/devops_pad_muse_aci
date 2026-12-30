# ACI-005 — Local Service API + History
Date: 2026-12-30. Scope: stdlib HTTP service, POST /api/submit {yaml} validates+parses+renders both views, stores history JSON, GET /api/history, GET /api/health. Retention keep. No auth yet (flagged), local only, no deploy/push/spend. Tests: submit valid/invalid, history retention, health, redaction.
