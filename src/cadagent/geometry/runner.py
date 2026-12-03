"""Sandboxed executor, run as a *separate process*:

    python -m cadagent.geometry.runner <code.py> <out_dir> [thickness_param]

OpenCASCADE can hard-crash on bad booleans; isolating it keeps the agent alive.
Writes <out_dir>/result.json (always, unless the process dies) plus model.step/.stl.
"""
from __future__ import annotations

import difflib
import inspect
import json
import math
import re
import sys
import time
import traceback
from pathlib import Path

import cadquery as cq

from .measure import measure, to_shape



def classify(exc: BaseException) -> str:
    """Label an exception as kernel (OpenCASCADE), api (wrong CadQuery call) or runtime."""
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
    """Hints for a wrong CadQuery call: closest real names, the real signature, the closed-sketch rule."""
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
    """Last n traceback lines, with this runner's own path hidden."""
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


def _range(*args):
    """range() that also takes whole-number floats (`range(0, 360, 360 / 5)`); 51.4 still raises the usual error."""
    return range(*(int(a) if isinstance(a, float) and a.is_integer() else a for a in args))


_AXES = {"X": (0, 1, 2), "Y": (1, 0, 2), "Z": (2, 0, 1)}     # drilling axis -> (axis, 1st point coord, 2nd)


MISSES: list[str] = []      # holes drill() could not place; reported as hints, the part is still built and rendered


def drill(body: cq.Workplane, d: float, points, axis: str = "Z") -> cq.Workplane:
    """Through holes of DIAMETER d at `points` ((x, y) for axis "Z", (y, z) for "X", (x, z) for "Y"), each cut
    along the axis through the whole part. A hole that misses the part is skipped and reported, not silent."""
    k, i, j = _AXES[axis.upper()]
    bb = body.val().BoundingBox()
    lo, size = (bb.xmin, bb.ymin, bb.zmin)[k] - 1, (bb.xlen, bb.ylen, bb.zlen)[k] + 2
    for pt in points:
        base, direction = [0.0] * 3, [0.0] * 3
        base[i], base[j], base[k], direction[k] = pt[0], pt[1], lo, 1.0
        v0 = body.val().Volume()
        body = body.cut(cq.Workplane().add(cq.Solid.makeCylinder(d / 2, size, cq.Vector(*base), cq.Vector(*direction))))
        if body.val().Volume() >= v0 - 1e-6:
            MISSES.append(f"drill: the hole at {tuple(pt)} along {axis} misses the part, which spans x "
                          f"{bb.xmin:.1f}..{bb.xmax:.1f}, y {bb.ymin:.1f}..{bb.ymax:.1f}, z {bb.zmin:.1f}..{bb.zmax:.1f}")
    return body


def circle_points(pcd: float, n: int, center=(0.0, 0.0), start_deg: float = 0.0) -> list[tuple[float, float]]:
    """n points equally spaced on a circle of DIAMETER pcd."""
    a0 = math.radians(start_deg)
    return [(center[0] + pcd / 2 * math.cos(a0 + 2 * math.pi * m / n),
             center[1] + pcd / 2 * math.sin(a0 + 2 * math.pi * m / n)) for m in range(int(n))]


def run(code_path: Path, out_dir: Path, thickness_param: str | None = None) -> dict:
    """Execute a script, measure the solid it builds and return the metrics or the classified error."""
    t0 = time.time()
    res: dict = {"ok": False}
    MISSES.clear()
    ns: dict = {"__name__": "__generated__", "range": _range, "drill": drill, "circle_points": circle_points}
    try:
        code = compile(code_path.read_text(encoding="utf-8"), "generated.py", "exec")
        exec(code, ns)  # noqa: S102  (AST-screened by the parent before we get here)
        obj = ns.get("result")
        if obj is None and callable(ns.get("build")):
            obj = ns["build"](ns.get("PARAMS", {}))
        shape = to_shape(obj)
        misses = list(dict.fromkeys(MISSES))      # from this build only, not the parametric re-build
        if shape is None:
            res.update(error_type="no_result",
                       error="No CAD shape found. The script must end with `result = build()` "
                             "returning a cq.Workplane containing one solid.")
            return res
        metrics = measure(shape, out_dir)
        metrics["params"] = {k: v for k, v in (ns.get("PARAMS") or {}).items() if isinstance(v, (int, float, str))}
        metrics["param_check"] = param_check(ns, metrics["volume"], thickness_param)
        res.update(ok=True, metrics=metrics, step_path=metrics["step_path"], stl_path=metrics["stl_path"],
                   hints=misses)
    except Exception as e:  # noqa: BLE001
        res.update(error_type=classify(e), error=f"{type(e).__name__}: {e}",
                   traceback_tail=tb_tail(e), hints=api_hints(e))
    finally:
        res["duration_s"] = round(time.time() - t0, 3)
    return res


def main() -> None:
    """Command line entry: run the script and write result.json into the output folder."""
    code_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    thickness_param = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else None
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run(code_path, out_dir, thickness_param)
    (out_dir / "result.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
