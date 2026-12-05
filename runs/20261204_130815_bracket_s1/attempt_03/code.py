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
    hole_d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, p["leg_width"], T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(p["leg_width"], W, T, centered=False).translate((L, 0, T))
    body = body.union(vertical_leg)
    
    # Holes in the horizontal leg
    horizontal_hole_points = circle_points(hole_d, 20)
    for point in horizontal_hole_points:
        body = drill(body, hole_d, [(point[0], point[1], T)], "Z")
    
    # Holes in the vertical leg
    vertical_hole_points = circle_points(hole_d, 20)
    for point in vertical_hole_points:
        body = drill(body, hole_d, [(point[0], point[1], T)], "Y")
    
    return body

result = build()
