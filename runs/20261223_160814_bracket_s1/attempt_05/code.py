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

    # main plate: 80 x 80 x 5
    plate = cq.Workplane("XY").box(L, L, T, centered=False)

    # cut out the 40 x 40 square from the top‑right corner to create the L shape
    cut = (cq.Workplane("XY")
           .box(W, W, T, centered=False)
           .translate((L - W, L - W, 0)))
    body = plate.cut(cut)

    # hole positions – 4 holes at (20,20), (60,20), (20,60), (60,60)
    hole_points = [
        (o, o),
        (o + s, o),
        (o, o + s),
        (o + s, o + s),
    ]

    # drill the holes through the whole thickness
    body = drill(body, d, hole_points, "Z")

    return body

result = build()
