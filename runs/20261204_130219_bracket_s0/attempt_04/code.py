import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "horizontal_leg_length": 40,
    "vertical_leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6
}

def build(p: dict = PARAMS) -> cq.Workplane:
    L, W, T = p["horizontal_leg_length"], p["vertical_leg_length"], p["plate_thickness"]
    W_leg = p["leg_width"]
    d_hole = p["hole_diameter"]
    
    # Create the horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W_leg, T, centered=False)
    
    # Create the vertical leg
    vertical_leg = cq.Workplane("XZ").box(W_leg, W, T, centered=False).translate((L, 0, 0))
    
    # Combine the legs
    body = horizontal_leg.union(vertical_leg)
    
    # Create the holes in the horizontal leg
    hole_points_h = circle_points(d_hole, 4, center=(L / 2, W_leg / 2))
    body = drill(body, d_hole, hole_points_h, "Z")
    
    # Create the holes in the vertical leg
    hole_points_v = circle_points(d_hole, 4, center=(L / 2 + W_leg / 2, W / 2))
    body = drill(body, d_hole, hole_points_v, "Z")
    
    return body

result = build()
