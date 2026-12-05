import cadquery as cq
import math

PARAMS = {
    "base_width": 40, "base_thickness": 6, "arm_length": 50, "arm_thickness": 3, "arm_width": 20,
    "hole_base_diameter": 6, "hole_arm_diameter": 6, "pcd_base_holes": 20, "load_lever_arm": 50, "load_wall_thickness": 3,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    base_w, base_t, arm_l, arm_t, arm_w, hole_d, pcd_holes = p["base_width"], p["base_thickness"], p["arm_length"], p["arm_thickness"], p["arm_width"], p["hole_base_diameter"], p["pcd_base_holes"]
    
    # Base: rectangular plate with two round holes
    base = cq.Workplane("XY").box(base_w, base_w, base_t, centered=False)
    base_holes = cq.Workplane("XY").circle(pcd_holes / 2).circle(hole_d / 2).extrude(base_t)
    base = base.cut(base_holes)
    
    # Arm: rectangular plate with one round hole
    arm = cq.Workplane("XY").box(arm_l, arm_w, arm_t, centered=False).translate((base_w / 2, 0, 0))
    arm_hole = cq.Workplane("XY").circle(hole_d / 2).extrude(arm_t)
    arm = arm.cut(arm_hole)
    
    # Connect base and arm
    connection = cq.Workplane("XY").box(arm_l, base_w, base_t, centered=False).translate((base_w / 2, 0, 0))
    body = base.union(arm).union(connection)
    
    # Holes last, with drill(): vertical holes at (x, y) points, the rib hole along Y at an (x, z) point
    base_hole_points = circle_points(pcd_holes, 2, center=(base_w / 2, base_w / 2))
    body = drill(body, hole_d, base_hole_points, "Z")
    arm_hole_point = [(base_w / 2 + arm_l / 2, base_w / 2)]
    body = drill(body, hole_d, arm_hole_point, "Z")
    
    return body

result = build()
