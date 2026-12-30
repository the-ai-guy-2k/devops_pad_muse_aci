# DevOpsPad — Engineering Documentation

**Locked build: Version 1.2 line, local AI (Ollama).** Tee locked Dec 30, 2026: "good build."
Live: https://taigtsp.duckdns.org/devopspad/ · Repo: https://github.com/the-ai-guy-2k/devops_pad_muse_aci

## 1. Intent
DevOpsPad is a Bubble D (IT professional tools) product: an operator pastes a
DevOps artifact and gets a trustworthy explanation of what it does, what it
touches, and what to watch — without reading raw YAML/HCL cold. First user is
Tee. Deterministic parser facts are the truth; AI only humanizes wording.

## 2. Inputs (auto-detected, 7 types)
GitHub Actions workflow YAML · Kubernetes manifests (multi-document) ·
Docker Compose · Dockerfile (case-insensitive) · Terraform HCL
(single/double quotes) · CloudFormation · DevSecOps scanner configs
(structural evidence only). Unknown/ambiguous input is rejected plainly (422).

## 3. Technology
Python 3.12 stdlib HTTP service (no framework), PyYAML, vanilla HTML/JS UI,
Ollama 0.40.26 local runtime with qwen2.5:0.5b (397 MB, CPU-only), systemd,
nginx reverse proxy on Drippy (DigitalOcean, 2 vCPU / 2 GB).

## 4. Modules
- `src/detect.py` — deterministic detector: signals, confidence, ambiguity.
- `src/parser.py` — GitHub Actions facts: triggers, jobs/needs order, runners,
  permissions, secret *names* only, artifacts, warnings. Handles YAML 1.1 `on:`.
- `src/artifacts.py` — facts + Engineering/Conversational rendering for the
  other six types; routes Actions to the rich parser.
- `src/render.py` — Engineering + Conversational views from one facts object;
  toggle is instant, both views same facts.
- `src/ai_explain.py` — Ollama humanizer: facts-only prompt, temperature 0.1,
  220-token cap, validator (length, no `secrets.`, no key material),
  deterministic fallback on any failure/timeout.
- `src/service.py` — API: POST /submit (immediate), GET /history, /health,
  queue/claim/explain/record retained for the Tim watcher path (UI disabled).
- `src/watcher.py` — poll/claim helper for Tim/Muse explanations (parked).
- `src/ui.html` — paste, Explain, Engineering|Conversational toggle, history.

## 5. Architecture
```
Operator paste → detector → parser facts (truth)
  → Engineering view (deterministic, authoritative)
  → Conversational view: Ollama humanizes facts → validator
      pass → shown · fail/timeout → deterministic conversational fallback
  → record kept in history (retention: keep)
```
Watcher/Tim queue remains in code but is not the UI path; pending Tim records
c772c442989c and 2195ea74dfae were left untouched at Tee's direction.

## 6. Guardrails and fallback
AI never sees secret values (names only), never invents resources by prompt
rule, output is length/secret validated, and every failure mode falls back to
the deterministic explanation. Engineering view is always authoritative;
small-model wording can be imperfect and is labeled by engine in the record.

## 7. Security and limits (honest)
Public, no auth — Tee accepted Dec 30, 2026. Anyone can submit and read
history. Do not paste real secrets. Auth/PIN is a later version. Ollama binds
127.0.0.1 only. Service binds 127.0.0.1:8791 behind nginx.

## 8. Testing
28/28 local suite (parser, render, service, artifacts): fixtures incl. real
TAIG Now + Nope workflows, golden file, redaction, invalid YAML, multi-doc K8,
lowercase Dockerfile, DevSecOps comment false-positive, Terraform quotes,
queue/validator, AI fallback. Live verified: all 7 types submit, K8 browser
paste-click-output, UI syntax node-checked after the Dec 30 fix.

## 9. Deployment
Current live deploy used Tee's authorized direct-deploy workaround.
Standing rule: all deployments through CI/CD GitHub Actions; workflow +
secrets (DRIPPY_SSH_KEY, DRIPPY_HOST) are in place, Actions runs were queued,
pipeline completion is parked work — not done, not claimed.

## 10. Cost
Ollama local: no per-call spend. Cost is Drippy compute (~7–12 s per
explanation on 2 vCPU) and Muse credits for build/operate. Any future
hosted AI (Tim/Muse service, API models, GPU) costs tokens/credits per
explanation — pricing must count it; deterministic fallback + caching are the
margin levers.

## 11. Emotional / operator layer
Built for the operator who is tired of cold manifests: plain words first,
proof underneath, no hype. The conversational view exists so the tool talks
like a teammate; the engineering view exists so it never lies to him.

## 12. Future
Auth/PIN, CI/CD pipeline completion, Tim/Muse AI service option, follow-up
questions, retention/delete controls, SaaS or Docker packaging, bigger local
model when hardware allows, TimBA audit of this lock.
