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
    L, W, T = p["horizontal_leg_length"], p["vertical_leg_length"], p["plate_thickness"]
    W_leg = p["leg_width"]
    d_hole = p["hole_diameter"]

    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)

    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W_leg, T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)

    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(W_leg, W, T, centered=False).translate((L, 0, T))
    body = body.union(vertical_leg)

    # Holes in the horizontal leg
    hole_points = circle_points(d_hole, 20)
    body = drill(body, d_hole, [(p["edge_dist"], W_leg / 2 - d_hole / 2) for p in hole_points], "Z")
    body = drill(body, d_hole, [(L - p["edge_dist"], W_leg / 2 - d_hole / 2) for p in hole_points], "Z")

    # Holes in the vertical leg
    body = drill(body, d_hole, [(L / 2 - d_hole / 2, p["edge_dist"]) for p in hole_points], "Y")
    body = drill(body, d_hole, [(L / 2 - d_hole / 2, W - p["edge_dist"]) for p in hole_points], "Y")

    return body

result = build()
