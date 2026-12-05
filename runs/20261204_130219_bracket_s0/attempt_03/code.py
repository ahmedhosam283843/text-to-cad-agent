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
    L, W, T = p["horizontal_leg_length"], p["vertical_leg_length"], p["plate_thickness"]
    W_leg = p["leg_width"]
    d_hole = p["hole_diameter"]

    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)

    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, W_leg, T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)

    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(W_leg, W, T, centered=False).translate((L, 0, T))
    body = body.union(vertical_leg)

    # Holes in horizontal leg
    def circle_points(pcd, n, center=(0, 0)):
        return [(center[0] + pcd / 2 * math.cos(2 * math.pi * i / n), center[1] + pcd / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]

    holes = circle_points(d_hole, 4, (L / 2, W_leg / 2))
    body = drill(body, d_hole, holes, "Z")

    # Holes in vertical leg
    holes = circle_points(d_hole, 4, (L + W_leg / 2, W / 2))
    body = drill(body, d_hole, holes, "Z")

    return body

result = build()
