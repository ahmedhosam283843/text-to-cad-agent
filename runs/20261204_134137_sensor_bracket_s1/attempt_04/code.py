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
    
    # Holes in the base
    base_holes = cq.Workplane("XY").circle(pcd_d / 2).circle(hole_d / 2).extrude(base_t)
    base = base.cut(base_holes)
    
    # Arm
    arm = cq.Workplane("XY").box(arm_l, arm_t, arm_t, centered=False).translate((base_w / 2, 0, base_t))
    
    # Hole in the arm
    arm_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t)
    arm = arm.cut(arm_hole)
    
    # Load-carrying wall
    load_wall = cq.Workplane("XY").box(load_l, load_t, arm_t, centered=False).translate((base_w / 2 + arm_l / 2, 0, base_t))
    arm = arm.union(load_wall)
    
    # Holes in the load-carrying wall
    load_wall_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t)
    arm = arm.cut(load_wall_hole)
    
    return arm

result = build()
