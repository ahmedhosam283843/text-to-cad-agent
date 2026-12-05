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
    V_L, V_W = p["vertical_leg_length"], p["leg_width"]
    H_D = p["hole_diameter"]
    
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    
    # Vertical leg
    vertical_leg = cq.Workplane("XY").box(V_L, W, T, centered=False).translate((L, 0, 0))
    body = base.union(vertical_leg)
    
    # Holes in the horizontal leg
    h_hole_points = circle_points(H_D, 2, center=(L / 2, W / 2))
    body = drill(body, H_D, h_hole_points, "Z")
    
    # Holes in the vertical leg
    v_hole_points = circle_points(H_D, 2, center=(L + V_L / 2, W / 2))
    body = drill(body, H_D, v_hole_points, "Z")
    
    return body

result = build()
