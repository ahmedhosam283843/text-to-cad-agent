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
    T, HL, VL, LW, HD = p["plate_thickness"], p["horizontal_leg_length"], p["vertical_leg_length"], p["leg_width"], p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(HL, VL, T, centered=False)
    
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(HL, LW, T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(LW, VL, T, centered=False).translate((HL, 0, T))
    body = body.union(vertical_leg)
    
    # Holes in the horizontal leg
    hole_points = circle_points(HD, 20, center=(HL / 2, LW / 2))
    body = drill(body, HD, hole_points, "Z")
    
    # Holes in the vertical leg
    hole_points = circle_points(HD, 20, center=(LW / 2, VL / 2))
    body = drill(body, HD, hole_points, "Y")
    
    return body

result = build()
