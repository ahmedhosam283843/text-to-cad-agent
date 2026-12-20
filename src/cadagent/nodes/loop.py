"""The generate -> execute -> verify -> repair loop, plus derive_checks and export."""
from __future__ import annotations

import ast
import json
import keyword
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from ..checks import derive_checks as _derive
from ..checks import run_checks
from ..config import ROOT
from ..schemas import AttemptRecord, CheckReport, CheckResult, Critique, ExecResult, PartSpec
from .common import (Ctx, attempt_dir, code_hash, extract_code, load_prompt, log_event,
                     spec_block, write_json)

ALLOWED_IMPORTS = {"cadquery", "math", "numpy"}
FORBIDDEN_CALLS = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "breakpoint"}


# ------------------------------------------------------------------ derive_checks
def derive_checks(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    checks = _derive(spec)
    log_event(state["run_dir"], "derive_checks", final_spec=spec, checks=[c.model_dump() for c in checks])
    return {"checks": checks, "attempt": 0}


# ------------------------------------------------------------------ generate
def _system_prompt() -> str:
    return load_prompt("codegen_system.md").replace("{example}", load_prompt("example_plate.py").strip())


def _generate_user(spec: PartSpec, checks) -> str:
    return (f"Write the CadQuery script for this part.\n\n{spec_block(spec, checks)}\n\n"
            f"PARAMS must contain exactly these keys: {', '.join(p.name for p in spec.params)}.")


def generate(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    user = _generate_user(spec, state["checks"])
    text, usage = ctx.llm.chat("generate", _system_prompt(), user, ctx.settings.temp_codegen, ctx.settings.seed)
    code = _code(text)
    attempt = state.get("attempt", 0) + 1
    log_event(state["run_dir"], "generate", attempt=attempt, prompt=user, response=text, usage=usage)
    return {"code": code, "attempt": attempt, "usage": [usage]}


# ------------------------------------------------------------------ execute
def ast_screen(code: str) -> ExecResult | None:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return ExecResult(ok=False, error_type="syntax", error=f"SyntaxError: {e.msg} (line {e.lineno})",
                          traceback_tail=f"line {e.lineno}: {e.text}",
                          hints=["Return only one complete Python code block, no prose inside it."])
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad = [a.name for a in node.names if a.name.split(".")[0] not in ALLOWED_IMPORTS]
        elif isinstance(node, ast.ImportFrom):
            bad = [node.module] if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS else []
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            bad = [node.func.id + "()"]
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            bad = [node.attr]
        else:
            bad = []
        if bad:
            return ExecResult(ok=False, error_type="forbidden", error=f"Forbidden: {', '.join(map(str, bad))}",
                              hints=["Only `import cadquery as cq`, `import math`, `import numpy` are allowed; no file I/O."])
    if "build" not in code or "PARAMS" not in code or "result" not in code:
        return ExecResult(ok=False, error_type="contract", error="Code contract violated",
                          hints=["Define PARAMS = {...}, def build(p=PARAMS) and end with result = build()."])
    return None


_SPLIT_NAME = re.compile(r"^\s*([A-Za-z_]\w*(?:[ \t]+[A-Za-z_]\w*)+)\s*=(?!=)", re.M)


def join_split_names(code: str) -> str:
    """Small models sometimes put a space inside a variable name (`V LW = p["vertical_leg_width"]`). If the code
    does not parse, join every such name wherever it is used; keep the result only if the code then parses."""
    try:
        ast.parse(code)
        return code
    except SyntaxError:
        pass
    fixed = code
    for m in _SPLIT_NAME.finditer(code):
        parts = m.group(1).split()
        if not any(keyword.iskeyword(w) for w in parts):
            fixed = re.sub(r"\b" + r"[ \t]+".join(map(re.escape, parts)) + r"\b", "".join(parts), fixed)
    try:
        ast.parse(fixed)
        return fixed
    except SyntaxError:
        return code


def _code(text: str) -> str:
    """The script in the model's answer, with the two deterministic fixes applied (before it is hashed or run)."""
    return int_params(join_split_names(extract_code(text)))


def int_params(code: str) -> str:
    """Write whole-number float values in the PARAMS dict as ints (5.0 -> 5): counts then work in range() etc.
    Lengths are unaffected (5 and 5.0 give the same geometry)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    spots = []
    for node in tree.body:
        if (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PARAMS" for t in node.targets)
                and isinstance(node.value, ast.Dict)):
            spots += [v for v in node.value.values if isinstance(v, ast.Constant) and isinstance(v.value, float)
                      and v.value.is_integer() and v.lineno == v.end_lineno]
    lines = code.splitlines(keepends=True)
    for v in sorted(spots, key=lambda v: (v.lineno, v.col_offset), reverse=True):
        ln = lines[v.lineno - 1].encode("utf-8")          # ast offsets count UTF-8 bytes
        lines[v.lineno - 1] = (ln[:v.col_offset] + str(int(v.value)).encode() + ln[v.end_col_offset:]).decode("utf-8")
    return "".join(lines)


def execute(state: dict, ctx: Ctx) -> dict:
    d = attempt_dir(state["run_dir"], state["attempt"])
    code = state["code"]
    (d / "code.py").write_text(code, encoding="utf-8")
    res = ast_screen(code)
    stderr = ""
    if res is None:
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
        t0 = time.time()
        try:
            proc = subprocess.run([sys.executable, "-m", "cadagent.geometry.runner", str(d / "code.py"), str(d),
                                   state["spec"].thickness_param or ""],
                                  capture_output=True, text=True, timeout=ctx.settings.exec_timeout_s, env=env,
                                  cwd=str(d), encoding="utf-8", errors="replace")
            stderr = "\n".join(proc.stderr.splitlines()[-15:])
            rj = d / "result.json"
            if rj.exists():
                res = ExecResult.model_validate(json.loads(rj.read_text(encoding="utf-8")))
            else:
                res = ExecResult(ok=False, error_type="crash", error=f"CAD kernel process died (exit {proc.returncode})",
                                 traceback_tail=stderr,
                                 hints=["Simplify the booleans; remove fillets/chamfers; avoid zero-thickness geometry."])
        except subprocess.TimeoutExpired:
            res = ExecResult(ok=False, error_type="timeout", error=f"Timed out after {ctx.settings.exec_timeout_s}s",
                             hints=["Avoid huge loops/patterns; build the part with a few simple operations."])
        res.duration_s = round(time.time() - t0, 3)
    if res.error_type == "kernel":
        res.hints.append("OpenCASCADE failed: remove fillets/chamfers first, make booleans overlap clearly (no coincident faces).")
    log_event(state["run_dir"], "execute", attempt=state["attempt"], code=code, result=res, stderr_tail=stderr)
    return {"exec_result": res}


# ------------------------------------------------------------------ verify
def verify(state: dict, ctx: Ctx) -> dict:
    res: ExecResult = state["exec_result"]
    d = attempt_dir(state["run_dir"], state["attempt"])
    if res.ok:
        report = run_checks(state["checks"], res.metrics)
        try:
            from ..geometry.render import render_stl
            failed = ", ".join(r.id for r in report.failed()) or "none"
            render_stl(res.stl_path, d / "render.png", f"{state.get('spec_name', '')} attempt {state['attempt']}: "
                       f"score {report.score:.0%}, failing: {failed}")
        except Exception as e:  # noqa: BLE001  (a missing picture must not stop the run)
            print(f"warning: no render.png for attempt {state['attempt']}: {e}", flush=True)
            log_event(state["run_dir"], "render", error=str(e))
    else:
        report = CheckReport(results=[CheckResult(id="execution", passed=False, hard=True,
                                                  measured=res.error_type or "error", expected="runs", hint=res.error)])
    (d / "checks.md").write_text(f"# Attempt {state['attempt']}: {'PASS' if report.passed else 'FAIL'}\n\n"
                                 + report.table() + "\n", encoding="utf-8")
    rec = AttemptRecord(attempt=state["attempt"], code_hash=code_hash(state["code"]), passed=report.passed,
                        score=report.score if res.ok else 0.0, error_type=res.error_type if not res.ok else
                        (None if report.passed else "geometry"),
                        failed_checks=[r.id for r in report.failed()], dir=str(d))
    out = {"report": report, "history": [rec]}
    best = state.get("best")
    if best is None or rec.score > best.score or (rec.passed and not best.passed):
        out.update(best=rec, best_report=report)
    log_event(state["run_dir"], "verify", attempt=state["attempt"], passed=report.passed, score=report.score,
              results=[r.model_dump() for r in report.results])
    return out


def route_after_verify(state: dict) -> str:
    if state["report"].passed or state["attempt"] >= state["max_attempts"]:
        return "export"
    return "critique" if state.get("critic") and state["exec_result"].ok else "repair"


# ------------------------------------------------------------------ critique (optional, --vision-model)
# A vision model describes the iso view of a failed attempt in plain words: which plates stand up, where they touch,
# where the holes are. It is NOT shown the spec: a small model given the spec (or the failed measurements) repeats
# it back instead of looking. Repair has the spec and compares. Pass/fail is still decided by the measured checks.
def critique(state: dict, ctx: Ctx) -> dict:
    d = attempt_dir(state["run_dir"], state["attempt"])
    try:
        from ..geometry.render import render_iso
        render_iso(state["exec_result"].stl_path, d / "iso.png")
        out, usage = ctx.vision_llm.structured("critique", load_prompt("vision_critic.md"),
                                               "Describe the part in the image.", Critique, image=d / "iso.png")
    except Exception as e:  # noqa: BLE001  (a missing description must never stop the run)
        log_event(state["run_dir"], "critique", attempt=state["attempt"], error=str(e))
        return {}
    seen = {"attempt": state["attempt"], "pieces": out.pieces.strip(), "holes": out.holes.strip()}
    with open(d / "checks.md", "a", encoding="utf-8") as f:
        f.write(f"\n## Vision model ({ctx.vision_llm.model}), iso.png\n\n- Pieces: {seen['pieces']}\n"
                f"- Holes: {seen['holes']}\n")
    log_event(state["run_dir"], "critique", attempt=state["attempt"], critique=out, usage=usage)
    return {"critiques": [seen], "usage": [usage]}


def _with_critique(hints: str, state: dict, attempt: int) -> str:
    """Add what the vision model saw in `attempt` to the repair hints."""
    seen = [c for c in state.get("critiques", []) if c["attempt"] == attempt]
    if not seen:
        return hints
    return ((hints or "## Hints\n") + "- What the part looks like (a vision model's description; it can be wrong, "
            f"so compare it with the spec): Pieces: {seen[0]['pieces']} Holes: {seen[0]['holes']}\n")


# ------------------------------------------------------------------ repair
# Measured on the 7B model: edits rarely improve a script (the model mostly copies the code it is shown), while a
# fresh script written with the list of failures often does. So:
#   1. edit:    first repair only. Show the code + only what fails -> fix it.
#   2. rewrite: every later repair, or when the edit is a copy of old code: a NEW script, without old code to copy
#               from, given the failures of the BEST attempt so far; new seed.
#   3. stop:    if the rewrite is a repeat as well, end the run instead of re-executing code with a known result.
def _problem_text(res: ExecResult | None, report: CheckReport) -> tuple[str, str]:
    if res is not None and not res.ok:
        prob = f"The script does not run. Error category: {res.error_type}\n{res.error}"
        if res.traceback_tail:
            prob += f"\nTraceback (last lines):\n```\n{res.traceback_tail}\n```"
        hints = res.hints
    else:
        failed = report.failed(hard_only=False)
        prob = "The script runs, but these measured checks fail:\n" + "\n".join(
            f"- {r.id}: measured {r.measured}; expected {r.expected}" for r in failed)
        ok = [r.id for r in report.results if r.passed]
        if ok:
            prob += f"\nThese already pass, keep them passing: {', '.join(ok)}."
        hints = (res.hints if res else []) + [f"[{r.id}] {r.hint}" for r in failed if r.hint]
    return prob, ("## Hints\n" + "\n".join(f"- {h}" for h in hints) + "\n") if hints else ""


def _outcome(h: AttemptRecord) -> str:
    if h.passed:
        return "passed"
    if h.error_type != "geometry":
        return f"did not run ({h.error_type})"
    return f"score {h.score:.2f}, failed {', '.join(h.failed_checks)}"


def repair(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    s = ctx.settings
    hist: list[AttemptRecord] = state["history"]
    last, best = hist[-1], state.get("best")
    # 1. fix the best version so far; a regression is not a good starting point
    if best is not None and best.attempt != last.attempt and best.score > last.score:
        base, code = best, (Path(best.dir) / "code.py").read_text(encoding="utf-8")
        problem, hints = _problem_text(None, state["best_report"])
        note = f" (attempt {best.attempt}, the best so far; later attempts scored lower)"
    else:
        base, code = last, state["code"]
        problem, hints = _problem_text(state["exec_result"], state["report"])
        note = f" (attempt {last.attempt})"
    hints = _with_critique(hints, state, base.attempt)
    history = "## All attempts so far\n" + "\n".join(f"- attempt {h.attempt}: {_outcome(h)}" for h in hist) + "\n"
    user = (load_prompt("repair.md").replace("{base_note}", note)
            .replace("{spec_block}", spec_block(spec, state["checks"])).replace("{code}", code.strip())
            .replace("{problem}", problem).replace("{hints}", hints).replace("{history}", history))
    seen = {h.code_hash for h in hist}
    usage, mode, temp, new = [], "edit", s.temp_codegen, None
    if len(hist) == 1:
        text, u = ctx.llm.chat("repair", _system_prompt(), user, temp, s.seed + state["attempt"])
        usage.append(u)
        new = _code(text)
        if code_hash(new) in seen:
            log_event(state["run_dir"], "repair", mode="edit", repeated_attempt=True, from_attempt=base.attempt)
    if new is None or code_hash(new) in seen:
        # 2. fresh script, without old code to copy from
        mode = "rewrite"
        user = (_generate_user(spec, state["checks"]) + "\n\n" + history
                + f"\nProblem with attempt {base.attempt}:\n{problem}\n\n{hints}\n"
                "Those versions did not work. Write a NEW script from scratch, do not repeat them; "
                "a different, simpler construction is fine.")
        text, u = ctx.llm.chat("rewrite", _system_prompt(), user, temp, s.seed + 100 + state["attempt"])
        usage.append(u)
        new = _code(text)
    if code_hash(new) in seen:
        # 3. nothing new to try: executing it again would only repeat a known result
        log_event(state["run_dir"], "repair", mode=mode, stalled=True, usage=usage)
        return {"stalled": True, "usage": usage}
    attempt = state["attempt"] + 1
    log_event(state["run_dir"], "repair", attempt=attempt, mode=mode, from_attempt=base.attempt, temperature=temp,
              prompt=user, response=text, usage=usage)
    return {"code": new, "attempt": attempt, "usage": usage}


def route_after_repair(state: dict) -> str:
    return "export" if state.get("stalled") else "execute"


# ------------------------------------------------------------------ export
def export(state: dict, ctx: Ctx) -> dict:
    """Best attempt -> model.py/.step/.stl + render.png at the top; attempt folders keep code, render, checks."""
    run_dir = Path(state["run_dir"])
    best: AttemptRecord | None = state.get("best")
    best_report = state.get("best_report")
    status = "failed"
    if best is not None and best.score > 0:
        status = "success" if best.passed else "partial"
        src = Path(best.dir)
        shutil.copy2(src / "code.py", run_dir / "model.py")
        if (src / "render.png").exists():
            shutil.copy2(src / "render.png", run_dir / "render.png")
        for name in ("model.step", "model.stl"):
            if (src / name).exists():
                shutil.move(str(src / name), run_dir / name)
    for h in state.get("history", []):         # attempts keep only code.py, render.png, checks.md
        for name in ("model.step", "model.stl", "result.json"):
            (Path(h.dir) / name).unlink(missing_ok=True)

    usage = state.get("usage", [])
    hist = state.get("history", [])
    summary = {
        "spec": state.get("spec_name"), "status": status, "success": status == "success",
        "attempts": state.get("attempt", 0), "max_attempts": state.get("max_attempts"),
        "pass_at_1": bool(hist and hist[0].passed),
        "stop_reason": ("passed" if status == "success" else "no new code" if state.get("stalled")
                        else "attempt limit"),
        "final_attempt": best.attempt if best else None, "final_score": best.score if best else 0.0,
        "model": ctx.llm.model, "spec_model": ctx.spec_llm.model,
        "vision_model": ctx.vision_llm.model if ctx.vision_llm else None, "clarified": bool(state.get("clarified")), "clarify_rounds": state.get("rounds", 0),
        "input_tokens": sum(u.input_tokens for u in usage), "output_tokens": sum(u.output_tokens for u in usage),
        "llm_calls": len(usage), "llm_time_s": round(sum(u.duration_s for u in usage), 2),
        "wall_time_s": round(time.time() - state.get("t_start", time.time()), 2),
        "attempt_history": [h.model_dump(exclude={"dir"}) for h in hist],
        "assumptions": state["spec"].assumptions if state.get("spec") else [],
        "config": {k: str(v) for k, v in vars(ctx.settings).items()},
    }
    write_json(run_dir / "summary.json", summary)
    (run_dir / "report.md").write_text(_report_md(state, summary, best, best_report), encoding="utf-8")
    log_event(state["run_dir"], "export", status=status, best=best)
    return {"status": status}


def _report_md(state: dict, summary: dict, best: AttemptRecord | None, best_report: CheckReport | None) -> str:
    """One human-readable page: spec, clarifications, final parameters, check results, attempt history."""
    spec: PartSpec | None = state.get("spec")
    L = [f"# {summary['spec']}: {summary['status']}", "", "## Spec", "", "> " + state["spec_text"].strip()]
    if state.get("clarifications"):
        L += ["", "## Clarifications" + (" (defaults, --auto)" if state.get("auto") else ""), "",
              "```", state["clarifications"], "```"]
    if spec:
        L += ["", "## Final parameters", "", "| param | value | source | note |", "|---|---|---|---|"]
        L += [f"| {p.name} | {p.value:g} | {p.source} | {p.note} |" for p in spec.params]
        if spec.assumptions:
            L += ["", "Assumptions:"] + [f"- {a}" for a in spec.assumptions]
    if best is not None and best_report is not None:
        L += ["", f"## Checks (attempt {best.attempt}, the best one)", "", best_report.table()]
    L += ["", "## Attempts (code, render and checks in attempt_NN/)", "",
          "| # | result | score | failed checks |", "|---|---|---|---|"]
    L += [f"| {h['attempt']} | {'pass' if h['passed'] else h['error_type']} | {h['score']:.2f} | "
          f"{', '.join(h['failed_checks'])} |" for h in summary["attempt_history"]]
    if state.get("critiques"):
        L += ["", f"## Vision model ({summary['vision_model']}): what it saw, given to repair", ""]
        L += [f"- attempt {c['attempt']}: {c['pieces']} {c['holes']}" for c in state["critiques"]]
    if summary["stop_reason"] == "no new code":
        L += ["", "Stopped early: the model only returned code that had already been tried."]
    L += ["", f"Model {summary['model']}: {summary['llm_calls']} LLM calls, {summary['input_tokens']} in / "
              f"{summary['output_tokens']} out tokens, {summary['wall_time_s']:.0f} s. Full record: log.jsonl."]
    return "\n".join(L) + "\n"
