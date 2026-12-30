# ACI-001 — Current Truth Inspection (DevOpsPad)

**Date:** December 30, 2026  
**Operator:** Tee  
**GVCA:** GVCA-DEVOPSPAD-001 accepted with amendments  
**Scope:** Inspect only. No code, no deploy, no commit, no push.

## Intent

Establish current truth before building: existing repo, infrastructure path, test fixtures, and the bounded plan for ACI-002.

## Amendments carried in

- Tee is user first; service first, SaaS/Docker packaging later.
- Static parser validates submitted workflow; watcher/API checks about every 2 minutes; Tim grabs via SSH/API, explains, returns explanation to UI.
- MVP = parser + explanation, standard and simple.
- Engineering / Conversational toggle: both views same facts, instant switch.
- Retention: keep submissions/history.
- Access: just Tee, no security yet — public-exposure risk flagged, not hidden.
- Path: Tim's pick `/devopspad/`.
- Watcher retry: Tim's call — 3 attempts, then honest pending/failed state.
- Follow-up questions: later, not MVP.
- Tests: Tim finds real + synthetic workflows.
- Audit: every ACI sent and ACR/response saved in repo Nebula docs, numbered and indexed, so GPT auditor can count interactions.

## Inspection tasks

1. Find existing DevOpsPad repo on GitHub; record URL, visibility, default branch, contents, last commit.
2. Confirm no local DevOpsPad checkout conflicts.
3. Identify real workflow fixtures from Tee's projects.
4. Define synthetic fixture set.
5. Plan ACI-002 bounded: parser core + fixture tests only.

## Out of scope

UI, watcher, API, deploy, Docker, SaaS, security implementation, repo writes.
