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
    hL, vL = p["horizontal_leg_length"], p["vertical_leg_length"]
    hole_d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(vL, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(hL, W, T, centered=False).translate((vL, 0, 0))
    body = base.union(horizontal_leg)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(vL, W, T, centered=False).translate((0, W / 2 - W / 2, 0))
    body = body.union(vertical_leg)
    
    # Holes in horizontal leg
    h = hole_d / 2
    points = circle_points(20, 4)
    for point in points:
        body = body.hole(hole_d, pos=(vL + point[0], W / 2, T / 2))
    
    # Holes in vertical leg
    points = circle_points(20, 4)
    for point in points:
        body = body.hole(hole_d, pos=(vL / 2, W / 2 + point[1], T / 2))
    
    return body

result = build()
