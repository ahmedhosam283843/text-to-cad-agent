import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3,
    "arm_width": 20, "hole_base_diameter": 6, "hole_arm_diameter": 6,
    "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, pcd_d, load_l, load_t = (
        p["base_width"], p["base_thickness"], p["arm_length"], p["arm_thickness"],
        p["arm_width"], p["hole_base_diameter"], p["pcd_base_holes"], p["load_lever_arm"], p["load_wall_thickness"]
    )
    
    # Base plate
    base = cq.Workplane("XY").box(base_w, base_t, base_t, centered=False)
    
    # Arm plate
    arm = cq.Workplane("XY").box(arm_w, arm_t, arm_l + 1, centered=False).translate((base_w / 2 - arm_w / 2, 0, base_t))
    
    # Holes in the base
    base_holes = cq.Workplane("XY").circle(pcd_d / 2).circle(hole_d / 2).extrude(base_t)
    base_holes = base_holes.translate((base_w / 2, base_t / 2, 0))
    base = base.cut(base_holes)
    
    # Hole in the arm
    arm_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_l + 1)
    arm_hole = arm_hole.translate((arm_w / 2, 0, base_t))
    arm = arm.cut(arm_hole)
    
    body = base.union(arm)
    
    # Drill holes through the full thickness
    base_hole_points = circle_points(pcd_d, 2, (base_w / 2, base_t / 2))
    arm_hole_point = (base_w / 2, 0, base_t)
    body = drill(body, hole_d, base_hole_points, "Z")
    body = drill(body, hole_d, [arm_hole_point], "Z")
    
    return body

result = build()
