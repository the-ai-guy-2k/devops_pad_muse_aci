# CI/CD Pipeline — DevOpsPad

Rule (Tee, Dec 30 2026): all deployments go through the CI/CD pipeline
with GitHub Actions. No direct Drippy deploy bypass.

## Pipeline (.github/workflows/ci.yml, ready locally)

1. `test` job on push/PR/manual: checkout, Python 3.12, install
   pyyaml+pytest, run full suite. Red = no deploy.
2. `deploy` job needs test, main only, production environment:
   SSH to Drippy, rsync to /opt/devopspad, venv + pyyaml,
   systemctl restart devopspad, health check /api/health.
   Secrets by name only: DRIPPY_SSH_KEY, DRIPPY_HOST
   (values in GitHub repo/environment secrets, never in code).

One-time host prep still needed before first CD run: systemd unit
devopspad (127.0.0.1:8791), nginx /devopspad/ locations, PIN/public
exposure decision. That prep is infrastructure, not app deployment;
app code only ever lands via pipeline.

## Exact Tee step to unblock (pick one)

A. Web add: github.com/the-ai-guy-2k/devops_pad_muse_aci ->
   Add file -> Create new file -> name `.github/workflows/ci.yml` ->
   paste workflow Tim provides -> Commit. Actions triggers immediately.
B. Permission: GitHub Settings -> Applications -> Muse GitHub App ->
   grant Workflows read/write + include devops_pad_muse_aci.
   Then Tim pushes workflow himself.

Also add repo secrets DRIPPY_SSH_KEY + DRIPPY_HOST before deploy job
can pass (Settings -> Secrets and variables -> Actions).
