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
    T = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    off = p["hole_offset_from_corner_mm"]
    sp = p["hole_spacing_mm"]

    # Horizontal leg: along X, width along Y
    horiz = (
        cq.Workplane("XY")
        .box(L, W, T, centered=False)          # corner at origin
    )

    # Vertical leg: along Y, width along X
    vert = (
        cq.Workplane("XY")
        .box(W, L, T, centered=False)          # corner at origin
    )

    body = horiz.union(vert)

    # Hole positions
    # Horizontal leg holes
    horiz_holes = [(off, W/2), (off + sp, W/2)]
    # Vertical leg holes
    vert_holes = [(W/2, off), (W/2, off + sp)]

    # Drill holes through the plate thickness
    body = drill(body, d, horiz_holes, "Z")
    body = drill(body, d, vert_holes, "Z")

    return body

result = build()
