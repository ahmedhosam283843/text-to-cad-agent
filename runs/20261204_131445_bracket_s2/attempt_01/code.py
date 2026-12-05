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
    h = p["vertical_leg_length"]
    d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(W, h, T, centered=False).translate((L, 0, 0))
    body = base.union(vertical_leg)
    
    # Holes in the horizontal leg
    horizontal_hole_points = circle_points(d, 20, center=(L / 2, W / 2))
    body = drill(body, d, horizontal_hole_points, "Z")
    
    # Holes in the vertical leg
    vertical_hole_points = circle_points(d, 20, center=(L + W / 2, h / 2))
    body = drill(body, d, vertical_hole_points, "Z")
    
    return body

result = build()
