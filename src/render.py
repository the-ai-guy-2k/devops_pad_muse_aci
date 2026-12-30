"""Render Engineering + Conversational explanations from parser facts.

Both views derive from the same facts object, so the UI toggle is instant
and the two views cannot disagree on facts.
"""


def _job_order(jobs):
    done, order, remaining = set(), [], list(jobs)
    while remaining:
        progressed = False
        for job in list(remaining):
            if all(n in done or n not in {j["id"] for j in jobs} for n in job["needs"]):
                order.append(job)
                done.add(job["id"])
                remaining.remove(job)
                progressed = True
        if not progressed:  # cycle: keep declared order, flagged in warnings upstream
            order.extend(remaining)
            break
    return order


def render_engineering(facts):
    if not facts.get("ok"):
        return f"# Workflow Error\n\n{facts.get('error', 'Unknown error')}\n"
    lines = [f"# {facts.get('name') or 'Unnamed Workflow'} — Engineering Explanation", ""]
    lines.append("## Triggers")
    for event in facts["triggers"]["events"]:
        lines.append(f"- `{event}`: {facts['triggers']['detail'].get(event)}")
    if facts["triggers"]["missing"]:
        lines.append("- MISSING: no triggers declared")
    lines += ["", "## Permissions", f"- Workflow: {facts.get('permissions') or 'not declared'}",
              "", "## Secrets / Variables (names only)",
              f"- Secrets: {', '.join(facts['secret_names']) or 'none'}",
              f"- Variables: {', '.join(facts['variable_names']) or 'none'}",
              "", "## Execution Order"]
    for i, job in enumerate(_job_order(facts["jobs"]), 1):
        lines.append(f"{i}. **{job['id']}** needs={job['needs'] or '[]'} runs-on={job['runs_on']} "
                     f"environment={job['environment']} matrix={job['matrix_keys'] or '[]'} "
                     f"timeout={job['timeout_minutes']} continue-on-error={job['continue_on_error']}")
        for step in job["steps"]:
            what = step["uses"] or step["run_first_line"] or "(unnamed)"
            lines.append(f"   - {step['name'] or what}: `{what}`")
    lines += ["", "## Artifacts"]
    lines += [f"- {a['job']}: {a['step'] or 'upload-artifact'}" for a in facts["artifact_uploads"]] or ["- none"]
    lines += ["", "## Warnings"]
    lines += [f"- {w}" for w in facts["warnings"]] or ["- none"]
    return "\n".join(lines) + "\n"


def render_conversational(facts):
    if not facts.get("ok"):
        return f"This workflow could not be read: {facts.get('error', 'unknown error')}. Fix the YAML and submit again.\n"
    name = facts.get("name") or "This workflow"
    events = ", ".join(facts["triggers"]["events"]) or "nothing (no trigger declared)"
    order = _job_order(facts["jobs"])
    parts = [f"{name} runs when: {events}."]
    if order:
        parts.append("It runs " + " then ".join(
            f"the {j['id']} job" + (f" (after {', '.join(j['needs'])})" if j["needs"] else "")
            + (f" in the {j['environment']} environment" if j["environment"] else "")
            for j in order) + ".")
    if facts["secret_names"]:
        parts.append(f"It needs these secrets by name: {', '.join(facts['secret_names'])}. Values are never shown.")
    if facts["artifact_uploads"]:
        parts.append("It saves build artifacts you can download from the run page.")
    if facts["warnings"]:
        parts.append("Heads up: " + "; ".join(facts["warnings"]) + ".")
    return " ".join(parts) + "\n"


def render_both(facts):
    return {"engineering": render_engineering(facts),
            "conversational": render_conversational(facts)}
