"""Sandboxed executor, run as a *separate process*:

    python -m cadagent.geometry.runner <code.py> <out_dir> [thickness_param]

OpenCASCADE can hard-crash on bad booleans; isolating it keeps the agent alive.
Writes <out_dir>/result.json (always, unless the process dies) plus model.step/.stl.
"""
from __future__ import annotations

import difflib
import inspect
import json
import re
import sys
import time
import traceback
from pathlib import Path

import cadquery as cq

from .measure import measure, to_shape



def classify(exc: BaseException) -> str:
    mod = type(exc).__module__ or ""
    name = type(exc).__name__
    msg = str(exc)
    if mod.startswith("OCP") or "StdFail" in name or name.startswith("Standard_") or \
            any(s in msg for s in ("BRep_API", "command not done", "Null TopoDS", "TopoDS")):
        return "kernel"
    if isinstance(exc, (AttributeError, NameError, TypeError, ImportError)):
        return "api"
    return "runtime"


def api_hints(exc: BaseException) -> list[str]:
    msg = str(exc)
    hints = []
    m = re.search(r"'(\w+)' object has no attribute '(\w+)'", msg) or \
        re.search(r"module '(\w+)' has no attribute '(\w+)'", msg)
    if m:
        owner, attr = m.groups()
        target = cq if owner == "cadquery" else getattr(cq, owner, None)
        if target is not None:
            names = [n for n in dir(target) if not n.startswith("_")]
            close = difflib.get_close_matches(attr, names, n=4, cutoff=0.5)
            hints.append(f"`{owner}.{attr}` does not exist in CadQuery."
                         + (f" Closest real names: {', '.join(close)}." if close else ""))
    m = re.search(r"(\w+)\.(\w+)\(\) (?:got an unexpected keyword argument|missing|takes)", msg)
    if m:
        cls, meth = m.groups()
        fn = getattr(getattr(cq, cls, None), meth, None)
        if fn is not None:
            try:
                hints.append(f"Real signature: {cls}.{meth}{inspect.signature(fn)}")
            except (TypeError, ValueError):
                pass
    if "No pending wires" in msg or "pending" in msg.lower():
        hints.append("extrude/cutThruAll need a closed 2D sketch first (rect/circle/polyline(...).close()).")
    return hints


def tb_tail(exc: BaseException, n: int = 15) -> str:
    lines = traceback.format_exception(type(exc), exc, exc.__traceback__)
    # drop frames from this runner, keep generated code + library frames
    text = "".join(lines).replace(str(Path(__file__).resolve()), "<runner>")
    return "\n".join(text.strip().splitlines()[-n:])


def param_check(ns: dict, base_volume: float, thickness_param: str | None = None) -> dict | None:
    """Rebuild with one param + 1 mm. With the spec's thickness param, volume must grow;
    otherwise (no thickness named) the first numeric param is changed and volume must change."""
    build, params = ns.get("build"), ns.get("PARAMS")
    if not callable(build) or not isinstance(params, dict):
        return {"ok": False, "error": "code does not define PARAMS dict and build(p) function"}
    numeric = [k for k, v in params.items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if thickness_param and thickness_param not in numeric:
        return {"ok": False, "param": thickness_param,
                "error": f"PARAMS has no numeric key '{thickness_param}' (the wall thickness named in the spec)"}
    key = thickness_param or (numeric[0] if numeric else None)
    if key is None:
        return {"ok": False, "error": "PARAMS has no numeric values"}
    p2 = dict(params)
    p2[key] = params[key] + 1.0
    try:
        shape2 = to_shape(build(p2))
        if shape2 is None:
            return {"ok": False, "param": key, "error": "build(p) with changed params returned nothing"}
        v2 = float(shape2.Volume())
        return {"ok": True, "param": key, "delta": 1.0, "base_volume": round(base_volume, 3),
                "new_volume": round(v2, 3), "new_valid": bool(shape2.isValid()),
                "new_n_solids": len(shape2.Solids()), "expect_increase": key == thickness_param}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "param": key, "error": f"{type(e).__name__}: {e}"}


def run(code_path: Path, out_dir: Path, thickness_param: str | None = None) -> dict:
    t0 = time.time()
    res: dict = {"ok": False}
    ns: dict = {"__name__": "__generated__"}
    try:
        code = compile(code_path.read_text(encoding="utf-8"), "generated.py", "exec")
        exec(code, ns)  # noqa: S102  (AST-screened by the parent before we get here)
        obj = ns.get("result")
        if obj is None and callable(ns.get("build")):
            obj = ns["build"](ns.get("PARAMS", {}))
        shape = to_shape(obj)
        if shape is None:
            res.update(error_type="no_result",
                       error="No CAD shape found. The script must end with `result = build()` "
                             "returning a cq.Workplane containing one solid.")
            return res
        metrics = measure(shape, out_dir)
        metrics["params"] = {k: v for k, v in (ns.get("PARAMS") or {}).items() if isinstance(v, (int, float, str))}
        metrics["param_check"] = param_check(ns, metrics["volume"], thickness_param)
        res.update(ok=True, metrics=metrics, step_path=metrics["step_path"], stl_path=metrics["stl_path"])
    except Exception as e:  # noqa: BLE001
        res.update(error_type=classify(e), error=f"{type(e).__name__}: {e}",
                   traceback_tail=tb_tail(e), hints=api_hints(e))
    finally:
        res["duration_s"] = round(time.time() - t0, 3)
    return res


def main() -> None:
    code_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    thickness_param = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run(code_path, out_dir, thickness_param)
    (out_dir / "result.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
