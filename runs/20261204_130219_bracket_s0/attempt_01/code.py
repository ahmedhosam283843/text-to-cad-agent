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
    hL, hW, hT = p["vertical_leg_length"], p["leg_width"], p["plate_thickness"]
    d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, hW, hT, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(hL, hW, hT, centered=False).translate((L, 0, T))
    
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Holes in the horizontal leg
    hole_points = circle_points(d, 8, center=(L / 2, W / 2))
    body = drill(body, d, hole_points, "Z")
    
    # Holes in the vertical leg
    hole_points = circle_points(d, 8, center=(L + hL / 2, W / 2))
    body = drill(body, d, hole_points, "Z")
    
    return body

result = build()
