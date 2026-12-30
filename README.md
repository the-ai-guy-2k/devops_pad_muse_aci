# DevOpsPad — GitHub Actions Artifact Intelligence

Paste a GitHub Actions workflow, get its execution explanation.
Engineering and Conversational views render from the same parser facts,
so the toggle is instant and the views cannot disagree.

## Run locally

```bash
pip install pyyaml
cd src && python3 service.py
# open http://127.0.0.1:8791/devopspad/
```

Watcher (polls pending queue every 120s):

```bash
cd src && python3 watcher.py
```

## API

- `POST /api/submit` — instant parse + both explanations, retained in history
- `POST /api/queue` — validate + pend for watcher/Tim explanation
- `GET /api/pending` — watcher grab list
- `POST /api/claim/{id}` — claim, retry limit 3 then failed
- `POST /api/explain/{id}` — return engineering + conversational by id
- `GET /api/history` — retained submissions
- `GET /api/health`

Secret values are never emitted; only secret/variable names.
No auth yet — local/Tee use, do not expose publicly without a gate.

## Audit

Nebula governed build: every ACI and ACR in `docs/nebula/`, indexed.

Current build: **Version 1.2.1** (auto-detect multi-artifact, deterministic).

Locked Version 1.2 local AI (Ollama). Engineer docs: docs/ENGINEERING.md
