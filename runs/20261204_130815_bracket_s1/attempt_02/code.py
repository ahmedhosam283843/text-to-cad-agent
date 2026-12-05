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
    T, H, V, W, D = p["plate_thickness"], p["horizontal_leg_length"], p["vertical_leg_length"], p["leg_width"], p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(H, V, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(H, W, T, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(W, V, T, centered=False).translate((H, 0, T))
    
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Holes in the horizontal leg
    h_circle_points = circle_points(D, 20, center=(H / 2, W / 2))
    body = drill(body, D, h_circle_points, "Z")
    
    # Holes in the vertical leg
    v_circle_points = circle_points(D, 20, center=(W / 2, V / 2))
    body = drill(body, D, v_circle_points, "Z")
    
    return body

result = build()
