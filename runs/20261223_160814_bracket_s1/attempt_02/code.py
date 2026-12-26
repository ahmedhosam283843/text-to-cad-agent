import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 40,          # overall thickness (height) of the bracket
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

    # Create a full square plate and then cut out a 40x40 square from one corner
    base = cq.Workplane("XY").box(L, L, T, centered=False)
    cutout = cq.Workplane("XY").box(W, W, T, centered=False)
    body = base.cut(cutout)

    # Hole positions
    horiz_holes = [(off, W/2), (off + sp, W/2)]
    vert_holes = [(W/2, off), (W/2, off + sp)]

    # Drill holes through the plate thickness
    body = drill(body, d, horiz_holes, "Z")
    body = drill(body, d, vert_holes, "Z")

    return body

result = build()
