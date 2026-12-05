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
    W2 = p["leg_width"]
    D = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W2, T, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(W2, W, T, centered=False).translate((L, 0, T))
    
    # Combine all parts
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Calculate circle points for holes
    circle_points = circle_points(D, 20)
    
    # Horizontal leg holes
    horizontal_holes = [(x, W2 / 2, T) for x in circle_points]
    body = drill(body, D, horizontal_holes, "Z")
    
    # Vertical leg holes
    vertical_holes = [(L / 2, y, T) for y in circle_points]
    body = drill(body, D, vertical_holes, "Z")
    
    return body


result = build()
