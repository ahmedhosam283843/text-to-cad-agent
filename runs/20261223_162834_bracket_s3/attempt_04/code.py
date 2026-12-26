import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 5,
    "leg_length_mm": 80,
    "leg_width_mm": 40,
    "hole_diameter_mm": 6,
    "hole_offset_from_corner_mm": 20,
    "hole_spacing_mm": 40,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    th = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    off = p["hole_offset_from_corner_mm"]
    sp = p["hole_spacing_mm"]

    # horizontal leg: x 0..L, y 0..W
    horiz = cq.Workplane("XY").box(L, W, th, centered=False)

    # vertical leg: x 0..W, y 0..L
    vert = cq.Workplane("XY").box(W, L, th, centered=False)

    # union to form L‑shaped bracket
    body = horiz.union(vert)

    # hole positions
    holes = [
        (off, off),                     # first hole in horizontal leg
        (off + sp, off),                # second hole in horizontal leg
        (off, off + sp),                # first hole in vertical leg
        (off + sp, off + sp),           # second hole in vertical leg
    ]

    # drill all holes through the entire thickness
    body = drill(body, d, holes, "Z")

    return body

result = build()
