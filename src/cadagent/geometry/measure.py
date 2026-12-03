"""Measure a CadQuery shape: validity, bbox, volume, topology, holes, wall thickness.

Holes: a hole = cylindrical face(s) whose surface normal points *towards* the axis
(material is outside the cylinder). Outer rims/bosses point away and are ignored.
OpenCASCADE often splits one hole into two half-cylinders, so faces are merged
by (axis line, radius) and their angular coverage is unioned in 1-degree bins.

Wall thickness: inward ray casting from points sampled on the triangulated surface.
"""
from __future__ import annotations

import math
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp_Face
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Pnt, gp_Vec


# ====================================================================== holes
def _canon_dir(d: np.ndarray) -> np.ndarray:
    """Unit axis direction with a fixed sign, so the same axis always compares equal."""
    d = d / np.linalg.norm(d)
    i = int(np.argmax(np.abs(d)))
    return -d if d[i] < 0 else d


def _frame(d: np.ndarray):
    """Two perpendicular unit vectors in the plane across axis d (used to measure angles round it)."""
    ref = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = ref - ref.dot(d) * d
    e1 /= np.linalg.norm(e1)
    return e1, np.cross(d, e1)


def _cylinder_faces(shape):
    """Yield every cylindrical face with radius, axis, inward/outward flag, angular coverage and axial extent."""
    for f in shape.Faces():
        ad = BRepAdaptor_Surface(f.wrapped, True)
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cyl = ad.Cylinder()
        ax = cyl.Axis()
        loc = np.array([ax.Location().X(), ax.Location().Y(), ax.Location().Z()])
        d = _canon_dir(np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()]))
        r = cyl.Radius()
        u0, u1 = ad.FirstUParameter(), ad.LastUParameter()
        v0, v1 = ad.FirstVParameter(), ad.LastVParameter()
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
        p, n = gp_Pnt(), gp_Vec()
        BRepGProp_Face(f.wrapped).Normal(um, vm, p, n)   # respects face orientation
        pt = np.array([p.X(), p.Y(), p.Z()])
        nv = np.array([n.X(), n.Y(), n.Z()])
        rel = pt - loc
        radial = rel - rel.dot(d) * d
        inward = float(nv.dot(radial)) < 0
        # axial extent: project the four UV corners on the axis
        ts = []
        for u in (u0, u1):
            for v in (v0, v1):
                q = ad.Value(u, v)
                ts.append(np.array([q.X(), q.Y(), q.Z()]).dot(d))
        q0 = loc - loc.dot(d) * d                     # axis point closest to origin
        # angular coverage in a frame common to all faces on this axis (1 deg bins)
        e1, e2 = _frame(d)
        bins = set()
        n_s = max(8, int(math.degrees(abs(u1 - u0)) * 2))
        for k in range(n_s + 1):
            q = ad.Value(u0 + (u1 - u0) * k / n_s, vm)
            v = np.array([q.X(), q.Y(), q.Z()]) - loc
            bins.add(int(math.degrees(math.atan2(v.dot(e2), v.dot(e1))) % 360))
        yield {"r": r, "dir": d, "q": q0, "inward": inward, "bins": bins,
               "tmin": min(ts), "tmax": max(ts)}


def find_holes(shape, tol: float = 0.02) -> dict:
    """Find the holes: merge inward cylinder faces on the same axis and radius into one hole each."""
    groups: list[dict] = []
    for c in _cylinder_faces(shape):
        if not c["inward"]:          # outward cylinder = boss / round edge, not a hole
            continue
        for g in groups:
            if (abs(g["r"] - c["r"]) < tol and abs(abs(g["dir"].dot(c["dir"])) - 1) < 1e-6
                    and np.linalg.norm(g["q"] - c["q"]) < tol):
                g["bins"] |= c["bins"]
                g["tmin"], g["tmax"] = min(g["tmin"], c["tmin"]), max(g["tmax"], c["tmax"])
                break
        else:
            groups.append(dict(c))

    holes = []
    for g in groups:
        tmid = 0.5 * (g["tmin"] + g["tmax"])
        centre = g["q"] + tmid * g["dir"]
        holes.append({
            "diameter": round(2 * g["r"], 4),
            "axis": [round(float(x), 6) for x in g["dir"]],
            "center": [round(float(x), 4) for x in centre],
            "length": round(g["tmax"] - g["tmin"], 4),
            "coverage_deg": len(g["bins"]),
            "complete": len(g["bins"]) >= 358,
        })
    holes.sort(key=lambda h: (-h["diameter"], h["center"]))
    return {"holes": holes}


def circular_pattern(holes: list[dict], centre: np.ndarray, axis: np.ndarray) -> dict:
    """Describe holes that should sit on one bolt circle around `centre`."""
    axis = axis / np.linalg.norm(axis)
    ref = np.array([1.0, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = ref - ref.dot(axis) * axis
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    radii, angles = [], []
    for h in holes:
        v = np.array(h["center"]) - centre
        v = v - v.dot(axis) * axis
        radii.append(float(np.linalg.norm(v)))
        angles.append(math.degrees(math.atan2(v.dot(e2), v.dot(e1))) % 360)
    angles.sort()
    gaps = [(angles[(i + 1) % len(angles)] - angles[i]) % 360 for i in range(len(angles))] if angles else []
    if len(angles) == 1:
        gaps = [360.0]
    return {
        "pcd_mean": 2 * float(np.mean(radii)) if radii else 0.0,
        "pcd_spread": 2 * (max(radii) - min(radii)) if radii else 0.0,
        "angles_deg": [round(a, 2) for a in angles],
        "gap_max_dev_deg": max(abs(g - 360 / len(angles)) for g in gaps) if gaps else 0.0,
    }


# ====================================================================== wall thickness
def wall_thickness(mesh: trimesh.Trimesh, n: int = 3000, seed: int = 0) -> dict:
    """Wall thickness (min, p1, p5, median) by casting rays inward from points sampled on the surface."""
    pts, fidx = trimesh.sample.sample_surface(mesh, n, seed=seed)
    normals = mesh.face_normals[fidx]
    eps = 1e-3
    origins = pts - normals * eps
    locs, ray_idx, _ = mesh.ray.intersects_location(origins, -normals, multiple_hits=False)
    if len(ray_idx) == 0:
        return {"min": None, "p1": None, "p5": None, "median": None, "n_rays": 0}
    d = np.linalg.norm(locs - origins[ray_idx], axis=1) + eps
    return {
        "min": round(float(d.min()), 3),
        "p1": round(float(np.percentile(d, 1)), 3),
        "p5": round(float(np.percentile(d, 5)), 3),
        "median": round(float(np.median(d)), 3),
        "n_rays": int(len(d)),
    }


# ====================================================================== shape metrics
def to_shape(obj) -> cq.Shape | None:
    """Turn whatever the generated code returned into a single cq.Shape."""
    if isinstance(obj, cq.Workplane):
        shapes = [o for o in obj.vals() if isinstance(o, cq.Shape)]
        if not shapes:
            return None
        obj = shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)
    if isinstance(obj, cq.Shape):
        solids = obj.Solids()
        if len(solids) == 1 and not isinstance(obj, cq.Solid):
            return solids[0]
        return obj
    return None


def brep_metrics(shape: cq.Shape) -> dict:
    """Solid count, validity, closed shells, volume and bounding box of a shape."""
    solids = shape.Solids()
    bb = shape.BoundingBox()
    shells = shape.Shells()
    return {
        "n_solids": len(solids),
        "is_valid": bool(shape.isValid()),
        "shells_closed": bool(shells) and all(BRep_Tool.IsClosed_s(s.wrapped) for s in shells),
        "volume": round(float(shape.Volume()), 3),
        "bbox": [round(bb.xlen, 4), round(bb.ylen, 4), round(bb.zlen, 4)],
        "bbox_sorted": sorted([round(bb.xlen, 4), round(bb.ylen, 4), round(bb.zlen, 4)], reverse=True),
    }


def measure(shape: cq.Shape, out_dir: Path, *, thickness: bool = True) -> dict:
    """All measurements of a shape; also exports model.step and model.stl into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    m = brep_metrics(shape)
    m.update(find_holes(shape))
    step, stl = out_dir / "model.step", out_dir / "model.stl"
    cq.exporters.export(shape, str(step))
    cq.exporters.export(shape, str(stl), tolerance=0.02, angularTolerance=0.1)
    mesh = trimesh.load_mesh(str(stl))
    m["mesh_watertight"] = bool(mesh.is_watertight)
    if thickness and mesh.is_watertight:
        m["wall"] = wall_thickness(mesh)
    m["step_path"], m["stl_path"] = str(step), str(stl)
    return m
