import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, "arm_width": 20,
    "hole_base_diameter": 6, "hole_arm_diameter": 6, "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, _, pcd_d, _, _ = p.values()
    
    # Base: rectangular plate with two round holes
    base = cq.Workplane("XY").box(base_w, base_w, base_t, centered=False)
    base_holes = circle_points(pcd_d, 2, center=(base_w / 2, base_w / 2))
    base = drill(base, hole_d, base_holes, "Z")
    
    # Arm: rectangular plate with one round hole
    arm = cq.Workplane("XY").box(arm_w, arm_l, arm_t, centered=False).translate((base_w / 2, 0, 0))
    arm_hole = (cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t + 1))
    arm = arm.cut(arm_hole)
    
    # Combine base and arm
    body = base.union(arm)
    
    return body

result = build()
