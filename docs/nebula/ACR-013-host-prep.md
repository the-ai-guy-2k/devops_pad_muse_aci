# ACR-013 — Host Prep Result
Date: 2026-12-30. Verdict: PARTIAL, pipeline gated.
Workflow in repo 0fb099e, Actions run 52826501984 queued at check.
Host prep done: /opt/devopspad/data, systemd devopspad enabled (not started, no code), nginx /devopspad/ + /api/devopspad/ both servers, backup /etc/nginx/taigtsp.bak-20261230-devopspad, nginx -t ok, public route 502 expected pre-deploy. UI subpath API fix ready push.
Deploy key generated on Drippy, public in authorized_keys, fingerprint SHA256:LPc7p14/6UJg3iJmXz4GYm0dXcpWj723pJ7E2UQ+ZfU. Private key never in chat/repo.
Blockers: repo secrets DRIPPY_SSH_KEY (private key value) + DRIPPY_HOST must be added in GitHub Settings > Secrets > Actions by Tee/secure browser route; Actions test must pass; deploy job then lands code.
Update: secrets DRIPPY_SSH_KEY + DRIPPY_HOST set via gh encrypted route, local key file deleted. Workflow dispatch run 52827870123 queued, test job queued at last check. Deploy pending Actions runner.
