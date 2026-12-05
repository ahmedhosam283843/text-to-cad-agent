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
    T, HL, VL, LW, HD = p["plate_thickness"], p["horizontal_leg_length"], p["vertical_leg_length"], p["leg_width"], p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(HL, LW, T, centered=False)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(VL, LW, T, centered=False).translate((HL, 0, 0))
    
    # Combine base and vertical leg
    body = base.union(vertical_leg)
    
    # Circle points for hole pattern
    circle_points = cq.circle_points(20, 4)
    
    # Horizontal holes
    for point in circle_points:
        body = drill(body, HD, [(point.x, point.y, T / 2)], "Z")
    
    # Vertical holes
    for point in circle_points:
        body = drill(body, HD, [(point.x, point.y, T / 2)], "Y")
    
    return body

result = build()
