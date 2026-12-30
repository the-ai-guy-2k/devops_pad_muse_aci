# ACR-010 — Deploy Prep Result
Date: 2026-12-30. Verdict: PARTIAL ready, blocked on exposure decision.
Drippy inspected SSH: ubuntu-s-2vcpu-2gb-sfo2, Python 3.12.3, nginx taigtsp locations pattern confirmed, port 8791 not in listen list head.
Deploy plan: /opt/devopspad clone public repo, venv pyyaml, systemd devopspad service 127.0.0.1:8791, nginx backup then /devopspad 301 + /devopspad/ proxy + /api/devopspad/ proxy both servers, nginx -t reload, verify public Host header + submit flow. Rollback: remove locations/service.
CI route: Tee adds .github/workflows/ci.yml via GitHub web UI (Create new file) OR grants Workflows permission to Muse GitHub App; then Actions runs pytest on push/PR. Until then CI/CD testing = local only, honest.
Blocker: service has no auth. Public /devopspad/ = anyone submit/read history. Tee choose PIN gate (Tim builds, Tee sets PIN) or accept public.
