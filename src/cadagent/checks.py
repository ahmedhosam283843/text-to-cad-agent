"""Acceptance checks: derived deterministically from the PartSpec, evaluated
deterministically on measured metrics. The LLM never grades its own work.

Every check is part-agnostic: it only uses what the spec states (envelope, holes,
patterns, thickness, material, mass budget, load), never knowledge of a part type."""
from __future__ import annotations

from collections import Counter

import numpy as np

from . import engineering
from .geometry.measure import circular_pattern
from .schemas import Check, CheckReport, CheckResult, PartSpec

BBOX_TOL = 0.5      # mm
HOLE_D_TOL = 0.1    # mm
MIN_LIGAMENT = 3.0  # mm, minimum material around holes / between features
PCD_TOL = 0.5       # mm
ANGLE_TOL = 0.5     # deg
THICK_RTOL = 0.05   # nominal thickness: median measured wall within 5 %


def _fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_fmt(x) for x in v) + "]"
    return str(v)


# ====================================================================== derive
def derive_checks(spec: PartSpec) -> list[Check]:
    t = spec.thickness
    checks = [
        Check(id="valid_solid", kind="valid", description="exactly one valid, closed, watertight solid"),
        Check(id="parametric", kind="param",
              description="build(p) with the thickness param + 1 mm stays one valid solid and gains volume"),
    ]
    envs = [sorted(e, reverse=True) for e in spec.envelopes if len(e) == 3]
    if envs:
        checks.append(Check(id="bbox", kind="bbox", description="overall size " + " or ".join(_fmt(e) for e in envs),
                            expected={"options": [{"label": "spec", "bbox": e} for e in envs], "tol": BBOX_TOL}))
    by_d = Counter()
    for g in spec.holes:
        by_d[str(float(g.diameter))] += g.count
    if by_d:
        desc = ", ".join(f"{n} x diameter {d}" for d, n in by_d.items())
        checks.append(Check(id="holes", kind="holes", description=f"holes: {desc}",
                            expected={"by_diameter": dict(by_d), "exact_total": True,
                                      "stated": sorted({p.value for p in spec.params})}))
        if any(g.through for g in spec.holes):
            min_len = (t - 0.1) if t else 0.0
            checks.append(Check(id="through", kind="through",
                                description="every hole is complete (full circle)"
                                            + (f" and at least {t:g} mm long (through the wall)" if t else ""),
                                expected={"min_length": round(min_len, 3)}))
    # circular patterns: only when the diameter identifies the group unambiguously
    diam_count = Counter(float(g.diameter) for g in spec.holes)
    for i, g in enumerate(spec.holes):
        if g.pattern == "circular" and g.count >= 3 and diam_count[float(g.diameter)] == 1:
            checks.append(Check(id=f"pattern_{i+1}", kind="pattern",
                                description=f"{g.count} holes of diameter {g.diameter:g} equally spaced on one circle"
                                            + (f" of diameter {g.pcd:g}" if g.pcd else ""),
                                expected={"diameter": float(g.diameter), "n": g.count, "pcd": g.pcd}))
    if t:
        checks.append(Check(id="wall", kind="wall", description=f"min wall / ligament >= {min(t, MIN_LIGAMENT):g} mm",
                            expected={"min": round(min(t, MIN_LIGAMENT) * 0.95, 3)}))
        checks.append(Check(id="thickness", kind="thickness",
                            description=f"nominal wall thickness (median of measured thickness) = {t:g} mm",
                            expected={"t": t, "rtol": THICK_RTOL}))
    if spec.mass_budget_g:
        checks.append(Check(id="mass", kind="mass", description=f"mass <= {spec.mass_budget_g:g} g",
                            expected={"max_g": spec.mass_budget_g, "density": engineering.density(spec.material)}))
    ld = spec.load
    if ld and ld.arm_mm and ld.section_width_mm:
        checks.append(Check(id="engineering", kind="engineering",
                            description=f"carries {ld.mass_kg:g} kg at {ld.g_load:g} g: f1 >= {engineering.F_MIN_HZ:g} Hz "
                                        f"and SF >= {engineering.SF_MIN:g} with the measured wall thickness",
                            expected={"mass_kg": ld.mass_kg, "g_load": ld.g_load, "arm": ld.arm_mm,
                                      "width": ld.section_width_mm, "material": engineering.material_key(spec.material),
                                      "f_min": engineering.F_MIN_HZ, "sf_min": engineering.SF_MIN}))
    return checks


# ====================================================================== verify
def _check_valid(m: dict, c: Check) -> CheckResult:
    ok = m["n_solids"] == 1 and m["is_valid"] and m["shells_closed"] and m.get("mesh_watertight", False)
    hint = ""
    if m["n_solids"] != 1:
        hint = (f"The result has {m['n_solids']} separate solids. Combine all pieces with .union() and make sure "
                "they overlap (share volume), not just touch at a face/edge.")
    elif not m["is_valid"] or not m["shells_closed"]:
        hint = "Shape is invalid/open. Avoid fillets and zero-thickness features; build from closed sketches and extrude."
    elif not m.get("mesh_watertight"):
        hint = "Mesh is not watertight; usually a self-intersection or a sliver from a near-coincident boolean."
    return CheckResult(id=c.id, passed=ok, hard=c.hard,
                       measured=f"solids={m['n_solids']} valid={m['is_valid']} closed={m['shells_closed']} watertight={m.get('mesh_watertight')}",
                       expected="solids=1 valid closed watertight", hint=hint)


def _check_bbox(m: dict, c: Check) -> CheckResult:
    got = m["bbox_sorted"]
    best, best_err = None, 1e9
    for opt in c.expected["options"]:
        err = max(abs(a - b) for a, b in zip(got, opt["bbox"]))
        if err < best_err:
            best, best_err = opt, err
    ok = best_err <= c.expected["tol"]
    hint = ""
    if not ok:
        diffs = [f"{g:.1f} should be {e:.1f}" for g, e in zip(got, best["bbox"]) if abs(g - e) > c.expected["tol"]]
        hint = (f"Overall size (sorted, orientation ignored) is {_fmt(got)}, expected {_fmt(best['bbox'])}: "
                + "; ".join(diffs) + ". Check box/extrude lengths and whether boxes are centered (box() is centered by default).")
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=_fmt(got),
                       expected=" or ".join(_fmt(o["bbox"]) for o in c.expected["options"]), hint=hint)


def _check_holes(m: dict, c: Check) -> CheckResult:
    holes = m.get("holes", [])
    want = {float(d): n for d, n in c.expected["by_diameter"].items()}
    got = Counter()
    unmatched = []
    for h in holes:
        for d in want:
            if abs(h["diameter"] - d) <= HOLE_D_TOL:
                got[d] += 1
                break
        else:
            unmatched.append(h["diameter"])
    ok = all(got[d] == n for d, n in want.items())
    # an opening whose diameter is a stated dimension (e.g. a bore the parse did not list as a hole) is not unexpected
    extra = [u for u in unmatched if not any(abs(u - v) <= HOLE_D_TOL for v in c.expected.get("stated", []))]
    if c.expected.get("exact_total"):
        ok = ok and not extra
    hint = ""
    if not ok:
        parts = []
        for d, n in want.items():
            if got[d] != n:
                parts.append(f"need {n} hole(s) of diameter {d}, found {got[d]}")
        for u in unmatched:
            for d in want:
                if abs(u - d / 2) <= HOLE_D_TOL:
                    parts.append(f"found a hole of diameter {u} = half of {d}: you passed a RADIUS where drill() expects a DIAMETER")
                elif abs(u - 2 * d) <= HOLE_D_TOL:
                    parts.append(f"found a hole of diameter {u} = twice {d}: circle() takes a RADIUS, not a diameter")
        if extra:
            parts.append(f"unexpected hole diameters: {sorted(extra)}")
        hint = "; ".join(parts)
    measured = ", ".join(f"{n}xØ{d}" for d, n in sorted(Counter(h["diameter"] for h in holes).items())) or "none"
    expected = ", ".join(f"{n}xØ{d}" for d, n in want.items())
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=measured, expected=expected, hint=hint)


def _axis_dist(a: dict, b: dict) -> float:
    """Distance between two parallel hole axes."""
    d = np.array(a["axis"], float)
    v = np.array(b["center"], float) - np.array(a["center"], float)
    return float(np.linalg.norm(v - v.dot(d) * d))


def _xyz(h: dict) -> str:
    return "(" + ", ".join(f"{x:.1f}" for x in h["center"]) + ")"


def _check_through(m: dict, c: Check) -> CheckResult:
    holes = m.get("holes", [])
    short = [h for h in holes if h["length"] < c.expected["min_length"]]
    partial = [h for h in holes if not h["complete"]]
    ok = bool(holes) and not short and not partial
    hint = []
    if short:
        hint.append(f"{len(short)} hole(s) are blind/too short (length {[h['length'] for h in short]} < {c.expected['min_length']:.1f}); "
                    "cut them through the full thickness.")
    if partial:
        hint.append(f"{len(partial)} hole(s) break out of an edge or into another feature (coverage {[h['coverage_deg'] for h in partial]} deg); "
                    "move them so they are fully surrounded by material.")
        overlaps = [(a, b) for i, a in enumerate(holes) for b in holes[i + 1:]
                    if abs(abs(np.dot(a["axis"], b["axis"])) - 1) < 1e-6
                    and _axis_dist(a, b) < (a["diameter"] + b["diameter"]) / 2]
        if overlaps:
            a, b = overlaps[0]
            hint.append(f"{len(overlaps)} pair(s) of holes overlap each other, e.g. centres {_xyz(a)} and {_xyz(b)} are only "
                        f"{_axis_dist(a, b):.1f} mm apart for Ø{a['diameter']:g}; place each hole once, with centres at "
                        f"least d + {MIN_LIGAMENT:g} mm apart (do not cut several offset copies of one hole).")
    if not holes:
        hint.append("no holes found")
    return CheckResult(id=c.id, passed=ok, hard=c.hard,
                       measured=f"min length {min((h['length'] for h in holes), default=0):.2f}, partial={len(partial)}",
                       expected=f">= {c.expected['min_length']:.2f}, all complete", hint=" ".join(hint))


def _check_pattern(m: dict, c: Check) -> CheckResult:
    e = c.expected
    grp = [h for h in m.get("holes", []) if abs(h["diameter"] - e["diameter"]) <= HOLE_D_TOL]
    if len(grp) != e["n"]:
        return CheckResult(id=c.id, passed=False, hard=c.hard, measured=f"{len(grp)} holes of diameter {e['diameter']:g}",
                           expected=f"{e['n']}", hint="fix the hole count first")
    centre = np.mean([h["center"] for h in grp], axis=0)
    pat = circular_pattern(grp, centre, np.array(grp[0]["axis"]))
    ok = pat["pcd_spread"] <= PCD_TOL and pat["gap_max_dev_deg"] <= ANGLE_TOL
    if e.get("pcd"):
        ok = ok and abs(pat["pcd_mean"] - e["pcd"]) <= PCD_TOL
    hint = ""
    if not ok:
        want = f"circle diameter {e['pcd']:g}, " if e.get("pcd") else ""
        half = e.get("pcd") and abs(pat["pcd_mean"] - e["pcd"] / 2) <= PCD_TOL
        hint = (f"Pattern of diameter-{e['diameter']:g} holes: circle diameter {pat['pcd_mean']:.2f} "
                f"(spread {pat['pcd_spread']:.2f}), angles {pat['angles_deg']}; need {want}{e['n']} holes "
                f"{360/e['n']:.0f} deg apart. "
                + (f"{pat['pcd_mean']:.2f} is HALF of {e['pcd']:g}: pass the full circle DIAMETER to "
                   "circle_points(pcd, n), do not divide it by 2." if half else
                   "Use circle_points(pcd, n) with the circle DIAMETER."))
    return CheckResult(id=c.id, passed=ok, hard=c.hard,
                       measured=f"circle {pat['pcd_mean']:.2f}, spread {pat['pcd_spread']:.2f}, "
                                f"max gap dev {pat['gap_max_dev_deg']:.2f} deg",
                       expected=(f"circle {e['pcd']:g}, " if e.get("pcd") else "") + f"{360/e['n']:.0f} deg spacing",
                       hint=hint)


def _check_wall(m: dict, c: Check) -> CheckResult:
    w = m.get("wall") or {}
    val = w.get("p1")
    ok = val is not None and val >= c.expected["min"]
    hint = "" if ok else (f"Thinnest wall/ligament ~{val} mm < {c.expected['min']} mm: plate too thin or a hole too close "
                          "to an edge, another hole or another feature.")
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=f"p1={val} min={w.get('min')}",
                       expected=f">= {c.expected['min']}", hint=hint)


def _check_thickness(m: dict, c: Check) -> CheckResult:
    med = (m.get("wall") or {}).get("median")
    t = c.expected["t"]
    ok = med is not None and abs(med - t) <= c.expected["rtol"] * t
    hint = "" if ok else (f"The dominant wall/plate thickness is {med} mm but should be {t:g} mm: "
                          "check the extrude distance / box size used for the walls.")
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=f"median {med}",
                       expected=f"{t:g} ± {c.expected['rtol']*100:.0f}%", hint=hint)


def _check_param(m: dict, c: Check) -> CheckResult:
    pc = m.get("param_check") or {}
    if not pc.get("ok"):
        return CheckResult(id=c.id, passed=False, hard=c.hard, measured=pc.get("error", "missing"),
                           expected="build(p) works with changed params",
                           hint="Define PARAMS = {...} and def build(p=PARAMS) that reads EVERY dimension from p[...]; "
                                "end with result = build().")
    dv = pc["new_volume"] - pc["base_volume"]
    moved = dv > 1e-6 if pc["expect_increase"] else abs(dv) > 1e-6
    ok = pc["new_valid"] and pc["new_n_solids"] == 1 and moved
    hint = "" if ok else (f"Changing p['{pc['param']}'] by +1 gave volume change {dv:+.1f} mm^3, valid={pc['new_valid']}, "
                          f"solids={pc['new_n_solids']}. All geometry must be computed from p[...], not hard-coded numbers.")
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=f"{pc['param']}+1 -> dV={dv:+.1f}, valid={pc['new_valid']}",
                       expected="valid, dV>0" if pc["expect_increase"] else "valid, dV!=0", hint=hint)


def _check_mass(m: dict, c: Check) -> CheckResult:
    g = m["volume"] * c.expected["density"]
    ok = g <= c.expected["max_g"]
    return CheckResult(id=c.id, passed=ok, hard=c.hard, measured=f"{g:.1f} g", expected=f"<= {c.expected['max_g']} g",
                       hint="" if ok else "Too heavy: reduce thickness or size, or add lightening holes.")


def _check_engineering(m: dict, c: Check) -> CheckResult:
    e = c.expected
    t = (m.get("wall") or {}).get("p5")
    if not t:
        return CheckResult(id=c.id, passed=False, hard=c.hard, measured="no thickness", expected="", hint="")
    r = engineering.cantilever(e["mass_kg"], e["arm"], e["width"], t, e["material"], e["g_load"])
    ok = r["f1_Hz"] >= e["f_min"] and r["safety_factor"] >= e["sf_min"]
    return CheckResult(id=c.id, passed=ok, hard=c.hard,
                       measured=f"t={t} f1={r['f1_Hz']}Hz SF={r['safety_factor']}",
                       expected=f"f1>={e['f_min']} SF>={e['sf_min']}",
                       hint="" if ok else "Too flexible/weak for the load: increase the wall thickness.")


_DISPATCH = {"valid": _check_valid, "bbox": _check_bbox, "holes": _check_holes,
             "through": _check_through, "pattern": _check_pattern, "thickness": _check_thickness,
             "wall": _check_wall, "param": _check_param, "mass": _check_mass, "engineering": _check_engineering}


def run_checks(checks: list[Check], metrics: dict) -> CheckReport:
    rep = CheckReport()
    for c in checks:
        try:
            rep.results.append(_DISPATCH[c.kind](metrics, c))
        except Exception as e:  # noqa: BLE001 - a broken checker must not kill the run
            rep.results.append(CheckResult(id=c.id, passed=False, hard=c.hard, measured=f"checker error: {e}"))
    return rep
