import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6,
    "hole_offset_1": 20,
    "hole_offset_2": 60,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    T = p["plate_thickness"]
    L = p["leg_length"]
    W = p["leg_width"]
    d = p["hole_diameter"]
    o1 = p["hole_offset_1"]
    o2 = p["hole_offset_2"]

    # Create the outer rectangle (80 x 40)
    outer = cq.Workplane("XY").box(L, W, T, centered=False)

    # Cut out the missing 40 x 40 square at the far end of the long leg
    cut = cq.Workplane("XY").box(W, W, T, centered=False).translate((L - W, 0, 0))
    body = outer.cut(cut)

    # Holes in the long leg (along X)
    body = drill(body, d, [(o1, W/2), (o2, W/2)], "Z")

    # Holes in the short leg (along Y)
    body = drill(body, d, [(W/2, o1), (W/2, o2)], "Z")

    return body

result = build()
