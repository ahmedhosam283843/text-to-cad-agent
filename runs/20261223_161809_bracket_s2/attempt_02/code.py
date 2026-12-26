import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 40,          # corrected thickness to match overall size
    "leg_length_mm": 80,
    "leg_width_mm": 40,
    "hole_diameter_mm": 6,
    "hole_offset_from_corner_mm": 20,
    "hole_spacing_mm": 40,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    T = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    off = p["hole_offset_from_corner_mm"]
    sp = p["hole_spacing_mm"]

    # horizontal leg: extends along X, width along Y
    h_leg = cq.Workplane("XY").box(L, W, T, centered=False)

    # vertical leg: extends along Y, width along X
    v_leg = cq.Workplane("XY").box(W, L, T, centered=False)

    # union to form the L‑shaped bracket
    body = h_leg.union(v_leg)

    # hole positions – four distinct holes
    h_holes = [(off, off), (off + sp, off)]
    v_holes = [(off, off), (off, off + sp)]

    # drill all holes through the plate thickness
    body = drill(body, d, h_holes, "Z")
    body = drill(body, d, v_holes, "Z")

    return body

result = build()
