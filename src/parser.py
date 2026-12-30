"""DevOpsPad GitHub Actions workflow parser core (ACI-002).

YAML in, structured facts out. Secret values are never emitted:
only secret/variable names referenced via ${{ secrets.NAME }} are collected.
"""
import json
import re
import sys

import yaml

SECRET_RE = re.compile(r"secrets\.([A-Za-z_][A-Za-z0-9_]*)")
VAR_RE = re.compile(r"vars\.([A-Za-z_][A-Za-z0-9_]*)")


def _collect_names(obj, pattern, found):
    if isinstance(obj, str):
        found.update(pattern.findall(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_names(v, pattern, found)
    elif isinstance(obj, list):
        for v in obj:
            _collect_names(v, pattern, found)


def _triggers(on):
    if on is None:
        return {"events": [], "detail": {}, "missing": True}
    if isinstance(on, str):
        return {"events": [on], "detail": {on: None}, "missing": False}
    if isinstance(on, list):
        return {"events": list(on), "detail": {e: None for e in on}, "missing": False}
    if isinstance(on, dict):
        detail = {}
        for event, cfg in on.items():
            detail[event] = cfg if cfg is None or isinstance(cfg, (dict, list, str)) else str(cfg)
        return {"events": sorted(on.keys()), "detail": detail, "missing": False}
    return {"events": [], "detail": {}, "missing": True}


def parse_workflow(text):
    """Return facts dict. Invalid YAML returns {'ok': False, 'error': ...}."""
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return {"ok": False, "error": f"Invalid YAML: {exc.__class__.__name__}"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "Workflow document is not a mapping"}

    # YAML 1.1 parses bare `on:` as boolean True.
    on = doc.get("on", doc.get(True))
    secrets, variables = set(), set()
    _collect_names(doc, SECRET_RE, secrets)
    _collect_names(doc, VAR_RE, variables)

    jobs = []
    raw_jobs = doc.get("jobs") or {}
    if isinstance(raw_jobs, dict):
        for job_id in sorted(raw_jobs.keys()):
            job = raw_jobs[job_id] or {}
            if not isinstance(job, dict):
                job = {}
            steps = []
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                steps.append({
                    "name": step.get("name"),
                    "uses": step.get("uses"),
                    "run_first_line": (str(step["run"]).strip().splitlines() or [None])[0] if step.get("run") else None,
                    "continue_on_error": bool(step.get("continue-on-error", False)),
                    "timeout_minutes": step.get("timeout-minutes"),
                })
            needs = job.get("needs") or []
            if isinstance(needs, str):
                needs = [needs]
            matrix = ((job.get("strategy") or {}).get("matrix")) if isinstance(job.get("strategy"), dict) else None
            env = job.get("environment")
            jobs.append({
                "id": job_id,
                "name": job.get("name"),
                "needs": list(needs),
                "runs_on": job.get("runs-on"),
                "environment": env.get("name") if isinstance(env, dict) else env,
                "permissions": job.get("permissions"),
                "matrix_keys": sorted(matrix.keys()) if isinstance(matrix, dict) else [],
                "timeout_minutes": job.get("timeout-minutes"),
                "continue_on_error": bool(job.get("continue-on-error", False)),
                "uses": job.get("uses"),
                "steps": steps,
            })

    artifacts = []
    for job in jobs:
        for step in job["steps"]:
            if step["uses"] and "upload-artifact" in str(step["uses"]):
                artifacts.append({"job": job["id"], "step": step["name"]})

    return {
        "ok": True,
        "name": doc.get("name"),
        "triggers": _triggers(on),
        "permissions": doc.get("permissions"),
        "concurrency": doc.get("concurrency"),
        "env_keys": sorted((doc.get("env") or {}).keys()) if isinstance(doc.get("env"), dict) else [],
        "secret_names": sorted(secrets),
        "variable_names": sorted(variables),
        "jobs": jobs,
        "artifact_uploads": artifacts,
        "warnings": (["missing triggers (on)"] if _triggers(on)["missing"] else [])
        + (["missing jobs"] if not jobs else [])
        + (["workflow permissions not declared"] if doc.get("permissions") is None else []),
    }


def main(argv):
    if len(argv) != 2:
        print("usage: parser.py <workflow.yml>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        facts = parse_workflow(fh.read())
    print(json.dumps(facts, indent=2, sort_keys=True))
    return 0 if facts["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
