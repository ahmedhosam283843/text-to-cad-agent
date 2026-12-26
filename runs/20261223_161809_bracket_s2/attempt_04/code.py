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

    # horizontal leg: x 0..L, y 0..W
    horiz = cq.Workplane("XY").box(L, W, T, centered=False)

    # vertical leg: x 0..W, y 0..L
    vert = cq.Workplane("XY").box(W, L, T, centered=False)

    body = horiz.union(vert)

    # hole positions
    # horizontal leg holes
    h_holes = [(o, o), (o + s, o)]
    # vertical leg holes
    v_holes = [(o, o), (o, o + s)]

    # combine all hole positions, ensuring they are unique
    all_holes = list({(x, y) for x, y in h_holes + v_holes})

    body = drill(body, d, all_holes, "Z")
    return body

result = build()
