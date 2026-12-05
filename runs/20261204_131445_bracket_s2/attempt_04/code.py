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
    
    # Create the base plate
    base = cq.Workplane("XY").box(HL, VL, T, centered=False)
    
    # Create the horizontal leg
    horizontal_leg = cq.Workplane("XY").box(HL, LW, T, centered=False).translate((0, 0, T))
    
    # Create the vertical leg
    vertical_leg = cq.Workplane("XZ").box(LW, VL, T, centered=False).translate((HL, 0, T))
    
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    
    # Calculate the positions for the holes
    hole_radius = HD / 2
    hole_positions = circle_points(20, 4)
    
    # Drill holes in the horizontal leg
    for pos in hole_positions:
        body = drill(body, HD, [(pos[0], pos[1], T)], "Z")
    
    # Drill holes in the vertical leg
    for pos in hole_positions:
        body = drill(body, HD, [(pos[0], pos[1], T)], "Z")
    
    return body

result = build()
