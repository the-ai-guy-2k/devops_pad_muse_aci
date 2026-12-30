# ACI-002 — Parser Core + Fixture Tests

**Date:** December 30, 2026  
**Operator:** Tee (go ahead build)  
**Scope:** Parser core only. YAML workflow in, structured facts JSON out. Fixture tests with evidence.  
**Out of scope:** UI, watcher, API, deploy, commit, push, spend, explanation rendering (ACI-003 candidate).

Extract: name, triggers, jobs (needs, runs-on, environment, matrix, permissions, steps with uses/run names), workflow permissions, secret names only, variable names, artifact uploads, concurrency, timeouts, continue-on-error. Invalid YAML = clean error result. Deterministic output. Secret values never emitted.
