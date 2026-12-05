import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "horizontal_leg_length": 40,
    "vertical_leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    L, W, T = p["horizontal_leg_length"], p["leg_width"], p["plate_thickness"]
    V_L, V_W, V_T = p["vertical_leg_length"], p["leg_width"], p["plate_thickness"]
    H_D = p["hole_diameter"]

    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)

    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(V_L, V_W, V_T, centered=False).translate((L, 0, 0))
    body = base.union(vertical_leg)

    # Holes in the horizontal leg
    h_hole_points = circle_points(20, 2)
    h_hole_points = [(x, 0) for x, y in h_hole_points]
    body = drill(body, H_D, h_hole_points, "Z")

    # Holes in the vertical leg
    v_hole_points = circle_points(20, 2)
    v_hole_points = [(0, y) for x, y in v_hole_points]
    body = drill(body, H_D, v_hole_points, "Z")

    return body

result = build()
