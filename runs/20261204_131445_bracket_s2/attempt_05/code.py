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
    W2 = p["leg_width"]
    D = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W2, T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(W2, W, T, centered=False).translate((L, 0, T))
    body = body.union(vertical_leg)
    
    # Holes in the horizontal leg
    holes_horizontal = circle_points(D, 4, center=(L / 2, W2 / 2))
    body = drill(body, D, holes_horizontal, "Z")
    
    # Holes in the vertical leg
    holes_vertical = circle_points(D, 4, center=(L + W2 / 2, W / 2))
    body = drill(body, D, holes_vertical, "Z")
    
    return body

result = build()
