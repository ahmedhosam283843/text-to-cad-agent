import cadquery as cq
import math

PARAMS = {
    "base_width": 40,
    "base_thickness": 6,
    "arm_length": 50,
    "arm_thickness": 3,
    "arm_width": 20,
    "hole_base_diameter": 6,
    "hole_arm_diameter": 6,
    "pcd_base_holes": 20,
    "load_lever_arm": 50,
    "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # Base
    base = cq.Workplane("XY").box(p["base_width"], p["base_thickness"], p["pcd_base_holes"], centered=False)
    
    # Holes in the base
    base_holes = cq.Workplane("XY").circle(p["hole_base_diameter"] / 2).extrude(p["pcd_base_holes"])
    base = base.cut(base_holes)
    
    # Arm
    arm = cq.Workplane("XY").box(p["arm_length"], p["arm_thickness"], p["base_thickness"], centered=False)
    arm = arm.translate((p["base_width"] / 2, 0, 0))
    
    # Hole in the arm
    arm_hole = cq.Workplane("XY").circle(p["hole_arm_diameter"] / 2).extrude(p["base_thickness"])
    arm = arm.cut(arm_hole)
    
    # Combine base and arm
    body = base.union(arm)
    
    # Drill holes through the full thickness
    base_hole_points = circle_points(p["pcd_base_holes"], 2, center=(p["base_width"] / 2, p["base_thickness"] / 2))
    body = drill(body, p["hole_base_diameter"], base_hole_points, "Z")
    
    arm_hole_point = (p["base_width"] / 2 + p["arm_length"] / 2, p["base_thickness"] / 2)
    body = drill(body, p["hole_arm_diameter"], [arm_hole_point], "Z")
    
    return body

result = build()
