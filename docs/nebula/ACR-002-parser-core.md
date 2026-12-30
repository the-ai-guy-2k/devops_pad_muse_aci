# ACR-002 — Parser Core Result

**Date:** December 30, 2026  
**Verdict:** PASS

## Built

- `src/parser.py` — workflow YAML to structured facts JSON: name, triggers, permissions, concurrency, env keys, secret names, variable names, jobs (needs/runs-on/environment/matrix/permissions/timeouts/continue-on-error/steps), artifact uploads, warnings.
- Fixtures: simple-ci, deploy (matrix/environment/secrets/artifacts/schedule/dispatch), invalid, redaction, real TAIG Now CI, real Nope CI.
- Golden file: `tests/golden/simple-ci.json`.

## Evidence

Test runner (pytest not installed; direct runner, same test functions):
7 passed, 0 failed — test_deploy, test_determinism, test_golden_simple_ci, test_invalid_yaml_clean_error, test_real_workflows_parse, test_redaction_no_secret_values, test_simple_ci.

Real TAIG Now workflow parsed: jobs production/staging/verify, artifact uploads found, concurrency captured.

## Limits (honest)

- Explanation rendering (Engineering/Conversational) not built — ACI-003 candidate.
- No UI/watcher/API/deploy/commit/push done.
- pytest absent in environment; tests are pytest-compatible functions run directly.
