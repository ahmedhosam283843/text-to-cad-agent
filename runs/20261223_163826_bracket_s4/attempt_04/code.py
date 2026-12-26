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
    D = p["hole_diameter_mm"]
    O = p["hole_offset_from_corner_mm"]
    S = p["hole_spacing_mm"]

    # Two legs as boxes, corner at the origin, spanning 0..L and 0..W
    leg1 = cq.Workplane("XY").box(L, W, T, centered=False)          # horizontal leg
    leg2 = cq.Workplane("XY").box(W, L, T, centered=False)          # vertical leg
    body = leg1.union(leg2)

    # Hole positions – one per leg, two per leg, spaced along the leg
    # Horizontal leg holes
    h_holes = [(O, O), (O + S, O)]
    # Vertical leg holes
    v_holes = [(O, O), (O, O + S)]

    # Combine all hole positions (four distinct points)
    hole_points = h_holes + v_holes

    # Drill all holes through the thickness along Z
    body = drill(body, D, hole_points, "Z")

    return body

result = build()
