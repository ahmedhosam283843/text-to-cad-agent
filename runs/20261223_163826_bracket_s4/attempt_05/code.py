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
    o = p["hole_offset_from_corner_mm"]
    s = p["hole_spacing_mm"]

    # horizontal leg: 80 x 40 x T, corner at origin
    horiz = cq.Workplane("XY").box(L, W, T, centered=False)

    # vertical leg: 40 x 80 x T, corner at origin
    vert = cq.Workplane("XY").box(W, L, T, centered=False)

    # union to form the L‑shaped bracket
    body = horiz.union(vert)

    # hole positions – four distinct points inside the L
    hole_points = [
        (o, o),                 # near the inner corner
        (o + s, o),             # along horizontal leg
        (o, o + s),             # along vertical leg
        (o + s, o + s),         # in the overlapping square
    ]

    # drill all holes through the thickness along Z
    body = drill(body, d, hole_points, "Z")

    return body

result = build()
