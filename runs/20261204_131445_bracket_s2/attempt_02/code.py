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
    d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W_leg, T, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(W_leg, W, T, centered=False).translate((L, 0, T))
    
    # Combine base, horizontal leg, and vertical leg
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Holes in the horizontal leg
    horizontal_hole_points = circle_points(d, 4, center=(L / 2, W_leg / 2))
    body = drill(body, d, horizontal_hole_points, "Z")
    
    # Holes in the vertical leg
    vertical_hole_points = circle_points(d, 4, center=(L + W_leg / 2, W / 2))
    body = drill(body, d, vertical_hole_points, "Z")
    
    return body

result = build()
