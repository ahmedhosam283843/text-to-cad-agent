import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, 
    "arm_width": 20, "hole_base_diameter": 6, "hole_arm_diameter": 6, 
    "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # Base
    base = cq.Workplane("XY").rect(p["base_width"], p["base_thickness"]).extrude(p["base_thickness"])
    
    # Arm
    arm = cq.Workplane("XY").rect(p["arm_width"], p["arm_thickness"]).extrude(p["arm_length"])
    arm = arm.translate((p["base_width"] / 2, 0, p["base_thickness"] / 2))
    
    # Holes in the base
    base_hole_points = circle_points(p["pcd_base_holes"], 2)
    base_hole_points = [(p["base_width"] / 2 + x, p["base_thickness"] / 2 + y) for x, y in base_hole_points]
    base_hole_points = [(x, y) for x, y in base_hole_points if -p["base_width"] / 2 <= x <= p["base_width"] / 2 and -p["base_thickness"] / 2 <= y <= p["base_thickness"] / 2]
    base = drill(base, p["hole_base_diameter"], base_hole_points, "Z")
    
    # Hole in the arm
    arm_hole_point = (p["arm_width"] / 2, p["arm_length"] / 2)
    arm = drill(arm, p["hole_arm_diameter"], [arm_hole_point], "Z")
    
    # Combine base and arm
    body = base.union(arm)
    
    return body

result = build()
