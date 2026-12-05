import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, "arm_width": 20,
    "hole_base_diameter": 6, "hole_arm_diameter": 6, "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, pcd_d, load_l, load_t = (
        p["base_width"], p["base_thickness"], p["arm_length"], p["arm_thickness"], p["arm_width"],
        p["hole_base_diameter"], p["hole_arm_diameter"], p["pcd_base_holes"], p["load_lever_arm"], p["load_wall_thickness"]
    )
    
    # Base
    base = cq.Workplane("XY").box(base_w, base_t, base_t, centered=False)
    
    # Arm
    arm = cq.Workplane("XY").box(arm_l, arm_t, arm_t, centered=False).translate((base_w / 2, 0, base_t))
    
    # Holes in the base
    base_holes = cq.Workplane("XY").circle(pcd_d / 2).circle(hole_d / 2).extrude(base_t)
    base_holes = base_holes.translate((base_w / 2 - pcd_d / 2, 0, 0))
    base_holes = base_holes.union(base_holes.mirror("X"))
    base = base.cut(base_holes)
    
    # Hole in the arm
    arm_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t)
    arm_hole = arm_hole.translate((arm_l / 2, 0, 0))
    arm = arm.cut(arm_hole)
    
    # Combine base and arm
    body = base.union(arm)
    
    # Drill holes through the part
    body = drill(body, hole_d, circle_points(pcd_d, 2), "Z")
    body = drill(body, hole_d, [(arm_l / 2, 0)], "Z")
    
    return body

result = build()
