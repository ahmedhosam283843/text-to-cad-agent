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
    offset = p["hole_offset_from_corner_mm"]
    spacing = p["hole_spacing_mm"]

    # horizontal leg: along X, from x=0..L, y=0..W
    h_leg = (
        cq.Workplane("XY")
        .box(L, W, T, centered=False)
        .translate((0, 0, 0))
    )

    # vertical leg: along Y, from y=0..L, x=0..W
    v_leg = (
        cq.Workplane("XY")
        .box(W, L, T, centered=False)
        .translate((0, 0, 0))
    )

    # union to make one solid
    body = h_leg.union(v_leg)

    # holes in horizontal leg
    body = drill(body, d, [(offset, offset), (offset + spacing, offset)], "Z")

    # holes in vertical leg
    body = drill(body, d, [(offset, offset), (offset, offset + spacing)], "Z")

    return body

result = build()
