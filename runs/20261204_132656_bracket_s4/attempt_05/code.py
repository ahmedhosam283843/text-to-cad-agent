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
    W_leg = p["leg_width"]
    D_hole = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W_leg, T, centered=False).translate((0, 0, T))
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(W_leg, W, T, centered=False).translate((L, 0, T))
    
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Calculate the positions for the holes
    hole_radius = D_hole / 2
    num_holes = 8
    angle_step = 2 * math.pi / num_holes
    
    # Horizontal leg holes
    for i in range(num_holes):
        angle = i * angle_step
        x = (L / 2) * (1 + math.cos(angle))
        y = (W_leg / 2) * (1 + math.sin(angle))
        body = drill(body, D_hole, [(x, y)], "Z")
    
    # Vertical leg holes
    for i in range(num_holes):
        angle = i * angle_step
        x = (L + W_leg / 2) * (1 + math.cos(angle))
        y = (W / 2) * (1 + math.sin(angle))
        body = drill(body, D_hole, [(x, y)], "Z")
    
    return body

result = build()
