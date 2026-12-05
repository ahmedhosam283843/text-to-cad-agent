import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, "arm_width": 20,
    "hole_base_diameter": 6, "hole_arm_diameter": 6, "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, _, _, _, _ = p.values()
    
    # Base
    base = cq.Workplane("XY").box(base_w, base_w, base_t, centered=False)
    
    # Arm
    arm = cq.Workplane("XY").box(arm_l, arm_w, arm_t, centered=False).translate((base_w, 0, 0))
    
    # Holes in the base
    base_holes = cq.Workplane("XY").circle(pcd_base_holes / 2).circle(hole_d / 2).extrude(base_t)
    base = base.cut(base_holes)
    
    # Hole in the arm
    arm_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t)
    arm = arm.cut(arm_hole)
    
    # Combine base and arm
    body = base.union(arm)
    
    # Drill holes through the body
    body = drill(body, hole_d, circle_points(pcd_base_holes, 2, center=(base_w / 2, base_w / 2)), "Z")
    body = drill(body, hole_d, [(base_w + arm_l / 2, arm_w / 2)], "Z")
    
    return body

result = build()
