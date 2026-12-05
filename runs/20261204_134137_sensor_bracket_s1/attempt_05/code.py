import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, "arm_width": 20,
    "hole_base_diameter": 6, "hole_arm_diameter": 6, "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, pcd_d, load_l, load_t = (
        p["base_width"], p["base_thickness"], p["arm_length"], p["arm_thickness"], p["arm_width"],
        p["hole_base_diameter"], p["hole_arm_diameter"], p["pcd_base_holes"], p["load_lever_arm"], p["load_wall_thickness"]
    )
    
    # Base plate
    base = cq.Workplane("XY").box(base_w, base_w, base_t, centered=False)
    
    # Holes in the base
    base = drill(base, hole_d, circle_points(pcd_d, 2), "Z")
    
    # Arm plate
    arm = cq.Workplane("XY").box(arm_w, arm_l, arm_t, centered=False).translate((base_w / 2, 0, 0))
    
    # Hole in the arm
    arm = drill(arm, hole_d, [(arm_w / 2, arm_l / 2)], "Z")
    
    # Load-carrying wall
    load_wall = cq.Workplane("XY").box(load_wall_thickness, load_l, base_t, centered=False).translate((base_w / 2, 0, base_t / 2))
    
    # Combine all parts
    body = base.union(arm).union(load_wall)
    
    return body

result = build()
