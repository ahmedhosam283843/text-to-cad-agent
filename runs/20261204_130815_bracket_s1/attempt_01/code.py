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
    H = p["vertical_leg_length"]
    d = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W, T, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(W, H, T, centered=False).translate((L, 0, T))
    
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Calculate hole positions
    circle_points = [(x, y) for x, y in circle_points(pcd=d, n=4, center=(L / 2, W / 2))]
    
    # Drill holes in the horizontal leg
    body = drill(body, d, circle_points, "Z")
    
    # Drill holes in the vertical leg
    body = drill(body, d, circle_points, "Y")
    
    return body

result = build()
