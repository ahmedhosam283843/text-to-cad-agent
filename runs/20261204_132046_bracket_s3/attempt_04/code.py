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
    leg_w = p["leg_width"]
    hole_d = p["hole_diameter"]
    
    # Create the horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, leg_w, T, centered=False)
    
    # Create the vertical leg
    vertical_leg = cq.Workplane("XZ").box(leg_w, W, T, centered=False).translate((L, 0, 0))
    
    # Create the L-shaped bracket
    body = horizontal_leg.union(vertical_leg)
    
    # Define the circle points for the holes
    circle_points = circle_points(pcd=hole_d, n=4, center=(L / 2, W / 2))
    
    # Drill holes in the horizontal leg
    body = drill(body, hole_d, circle_points, "Z")
    
    # Drill holes in the vertical leg
    body = drill(body, hole_d, circle_points, "Y")
    
    return body

result = build()
