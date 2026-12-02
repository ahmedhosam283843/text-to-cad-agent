"""The generate -> execute -> verify -> repair loop, plus derive_checks and export."""
from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from ..checks import derive_checks as _derive
from ..checks import run_checks
from ..config import ROOT
from ..schemas import AttemptRecord, CheckReport, CheckResult, ExecResult, PartSpec
from .common import (Ctx, attempt_dir, code_hash, extract_code, load_prompt, log_event,
                     spec_block, write_json)

ALLOWED_IMPORTS = {"cadquery", "math", "numpy"}
FORBIDDEN_CALLS = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "breakpoint"}


# ------------------------------------------------------------------ derive_checks
def derive_checks(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    checks = _derive(spec)
    run_dir = Path(state["run_dir"])
    write_json(run_dir / "checks.json", [c.model_dump() for c in checks])
    lines = ["", "# Final parameters", "", "| param | value | source | note |", "|---|---|---|---|"]
    lines += [f"| {p.name} | {p.value:g} | {p.source} | {p.note} |" for p in spec.params]
    lines += ["", "## Assumptions", ""] + [f"- {a}" for a in spec.assumptions or ["none (spec complete)"]]
    with open(run_dir / "assumptions.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    write_json(run_dir / "final_spec.json", spec)
    log_event(state["run_dir"], "derive_checks", checks=[c.model_dump() for c in checks])
    return {"checks": checks, "attempt": 0, "temperature": ctx.settings.temp_codegen}


# ------------------------------------------------------------------ generate
def _system_prompt() -> str:
    return (load_prompt("codegen_system.md")
            .replace("{cheatsheet}", load_prompt("cheatsheet.md"))
            .replace("{example}", load_prompt("example_plate.py").strip()))


def generate(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    user = (f"Write the CadQuery script for this part.\n\n{spec_block(spec, state['checks'])}\n\n"
            f"PARAMS must contain exactly these keys: {', '.join(p.name for p in spec.params)}.")
    text, usage = ctx.llm.chat("generate", _system_prompt(), user, state["temperature"], ctx.settings.seed)
    code = extract_code(text)
    attempt = state.get("attempt", 0) + 1
    d = attempt_dir(state["run_dir"], attempt)
    (d / "prompt.txt").write_text(user, encoding="utf-8")
    (d / "llm_response.txt").write_text(text, encoding="utf-8")
    log_event(state["run_dir"], "generate", attempt=attempt, usage=usage)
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


def execute(state: dict, ctx: Ctx) -> dict:
    d = attempt_dir(state["run_dir"], state["attempt"])
    code = state["code"]
    (d / "code.py").write_text(code, encoding="utf-8")
    res = ast_screen(code)
    if res is None:
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
        t0 = time.time()
        try:
            proc = subprocess.run([sys.executable, "-m", "cadagent.geometry.runner", str(d / "code.py"), str(d),
                                   state["spec"].thickness_param or ""],
                                  capture_output=True, text=True, timeout=ctx.settings.exec_timeout_s, env=env,
                                  cwd=str(d), encoding="utf-8", errors="replace")
            for name, text in (("stdout.txt", proc.stdout), ("stderr.txt", proc.stderr)):
                if text.strip():
                    (d / name).write_text(text, encoding="utf-8")
            rj = d / "result.json"
            if rj.exists():
                res = ExecResult.model_validate(json.loads(rj.read_text(encoding="utf-8")))
            else:
                res = ExecResult(ok=False, error_type="crash", error=f"CAD kernel process died (exit {proc.returncode})",
                                 traceback_tail="\n".join(proc.stderr.splitlines()[-15:]),
                                 hints=["Simplify the booleans; remove fillets/chamfers; avoid zero-thickness geometry."])
        except subprocess.TimeoutExpired:
            res = ExecResult(ok=False, error_type="timeout", error=f"Timed out after {ctx.settings.exec_timeout_s}s",
                             hints=["Avoid huge loops/patterns; build the part with a few simple operations."])
        res.duration_s = round(time.time() - t0, 3)
    if res.error_type == "kernel":
        res.hints.append("OpenCASCADE failed: remove fillets/chamfers first, make booleans overlap clearly (no coincident faces).")
    write_json(d / "result.json", res)   # one execution record (replaces the runner's raw file)
    log_event(state["run_dir"], "execute", attempt=state["attempt"], ok=res.ok, error_type=res.error_type,
              error=res.error[:300], duration_s=res.duration_s)
    return {"exec_result": res}


# ------------------------------------------------------------------ verify
def verify(state: dict, ctx: Ctx) -> dict:
    res: ExecResult = state["exec_result"]
    d = attempt_dir(state["run_dir"], state["attempt"])
    if res.ok:
        report = run_checks(state["checks"], res.metrics)
        try:
            from ..geometry.render import render_stl
            render_stl(res.stl_path, d / "render.png", f"{state.get('spec_name', '')} attempt {state['attempt']}")
        except Exception as e:  # noqa: BLE001
            log_event(state["run_dir"], "render", error=str(e))
    else:
        report = CheckReport(results=[CheckResult(id="execution", passed=False, hard=True,
                                                  measured=res.error_type or "error", expected="runs", hint=res.error)])
    rec = AttemptRecord(attempt=state["attempt"], code_hash=code_hash(state["code"]), passed=report.passed,
                        score=report.score if res.ok else 0.0, error_type=res.error_type if not res.ok else
                        (None if report.passed else "geometry"),
                        failed_checks=[r.id for r in report.failed()], dir=str(d))
    best = state.get("best")
    if best is None or rec.score > best.score or (rec.passed and not best.passed):
        best = rec
    write_json(d / "report.json", {"passed": report.passed, "score": report.score,
                                   "results": [r.model_dump() for r in report.results]})
    log_event(state["run_dir"], "verify", attempt=state["attempt"], passed=report.passed, score=report.score,
              failed=rec.failed_checks)
    return {"report": report, "history": [rec], "best": best}


def route_after_verify(state: dict) -> str:
    if state["report"].passed or state["attempt"] >= state["max_attempts"]:
        return "export"
    return "repair"


# ------------------------------------------------------------------ repair
def _problem_text(res: ExecResult, report: CheckReport) -> tuple[str, str]:
    if not res.ok:
        prob = f"Error category: {res.error_type}\n{res.error}"
        if res.traceback_tail:
            prob += f"\nTraceback (last lines):\n```\n{res.traceback_tail}\n```"
        hints = res.hints
    else:
        failed = report.failed(hard_only=False)
        prob = "The script ran, but the measured geometry fails these checks:\n\n" + report.table()
        hints = [f"[{r.id}] {r.hint}" for r in failed if r.hint]
    return prob, ("## Hints\n" + "\n".join(f"- {h}" for h in hints) + "\n") if hints else ""


def repair(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    res: ExecResult = state["exec_result"]
    problem, hints = _problem_text(res, state["report"])
    older = state.get("history", [])[:-1]
    history = ""
    if older:
        history = "## Earlier attempts (summary)\n" + "\n".join(
            f"- attempt {h.attempt}: {'error ' + str(h.error_type) if h.score == 0 else 'failed ' + ', '.join(h.failed_checks)}"
            for h in older) + "\n"
    user = (load_prompt("repair.md").replace("{attempt}", str(state["attempt"]))
            .replace("{spec_block}", spec_block(spec, state["checks"])).replace("{code}", state["code"].strip())
            .replace("{problem}", problem).replace("{hints}", hints).replace("{history}", history))
    seen = {h.code_hash for h in state.get("history", [])}
    temp = state["temperature"]
    usage = []
    for _ in range(2):
        text, u = ctx.llm.chat("repair", _system_prompt(), user, temp, ctx.settings.seed + state["attempt"])
        usage.append(u)
        code = extract_code(text)
        if code_hash(code) not in seen:
            break
        log_event(state["run_dir"], "repair", duplicate_code=True, temperature=temp)
        temp = min(1.0, temp + ctx.settings.temp_bump)
        user += "\n\nWARNING: you returned exactly the same code as before. You MUST change the code to fix the failures."
    attempt = state["attempt"] + 1
    d = attempt_dir(state["run_dir"], attempt)
    (d / "prompt.txt").write_text(user, encoding="utf-8")
    (d / "llm_response.txt").write_text(text, encoding="utf-8")
    log_event(state["run_dir"], "repair", attempt=attempt, temperature=temp, usage=usage)
    return {"code": code, "attempt": attempt, "usage": usage, "temperature": temp}


# ------------------------------------------------------------------ export
def export(state: dict, ctx: Ctx) -> dict:
    run_dir = Path(state["run_dir"])
    best: AttemptRecord | None = state.get("best")
    final = run_dir / "final"
    final.mkdir(exist_ok=True)
    status = "failed"
    if best is not None and best.score > 0:
        status = "success" if best.passed else "partial"
        src = Path(best.dir)
        for name in ("render.png", "code.py"):
            if (src / name).exists():
                shutil.copy2(src / name, final / name)
        for name in ("model.step", "model.stl"):          # models live only in final/
            if (src / name).exists():
                shutil.move(str(src / name), final / name)
        rep = json.loads((src / "report.json").read_text(encoding="utf-8"))
        table = CheckReport(results=[CheckResult(**r) for r in rep["results"]]).table()
        (final / "report.md").write_text(table + "\n", encoding="utf-8")
    for h in state.get("history", []):                     # drop the other attempts' models
        for name in ("model.step", "model.stl"):
            (Path(h.dir) / name).unlink(missing_ok=True)
    usage = state.get("usage", [])
    hist = state.get("history", [])
    summary = {
        "spec": state.get("spec_name"), "status": status, "success": status == "success",
        "attempts": state.get("attempt", 0), "max_attempts": state.get("max_attempts"),
        "pass_at_1": bool(hist and hist[0].passed),
        "final_attempt": best.attempt if best else None, "final_score": best.score if best else 0.0,
        "model": ctx.llm.model, "clarified": bool(state.get("clarified")),
        "input_tokens": sum(u.input_tokens for u in usage), "output_tokens": sum(u.output_tokens for u in usage),
        "llm_calls": len(usage), "llm_time_s": round(sum(u.duration_s for u in usage), 2),
        "wall_time_s": round(time.time() - state.get("t_start", time.time()), 2),
        "attempt_history": [h.model_dump() for h in hist],
        "assumptions": state["spec"].assumptions if state.get("spec") else [],
    }
    write_json(run_dir / "summary.json", summary)
    log_event(state["run_dir"], "export", status=status, best=best)
    return {"status": status}
