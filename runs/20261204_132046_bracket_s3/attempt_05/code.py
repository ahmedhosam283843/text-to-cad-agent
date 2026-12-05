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
    horizontal_leg = cq.Workplane("XY").box(W_leg, W, T, centered=False).translate((0, 0, T))
    body = base.union(horizontal_leg)

    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(L, W_leg, T, centered=False).translate((L, 0, T))
    body = body.union(vertical_leg)

    # Holes in the horizontal leg
    holes_horizontal = cq.Workplane("XY").circle(d_hole / 2).extrude(T)
    holes_horizontal = holes_horizontal.translate((W_leg / 2, W / 2 - d_hole / 2, 0))
    holes_horizontal = holes_horizontal.rotate((W_leg / 2, W / 2 - d_hole / 2, 0), (0, 0, 1), 90)
    holes_horizontal = holes_horizontal.rotate((W_leg / 2, W / 2 - d_hole / 2, 0), (0, 1, 0), 45)
    body = body.cut(holes_horizontal)

    # Holes in the vertical leg
    holes_vertical = cq.Workplane("XZ").circle(d_hole / 2).extrude(T)
    holes_vertical = holes_vertical.translate((L / 2, W_leg / 2, 0))
    holes_vertical = holes_vertical.rotate((L / 2, W_leg / 2, 0), (0, 0, 1), 90)
    holes_vertical = holes_vertical.rotate((L / 2, W_leg / 2, 0), (1, 0, 0), 45)
    body = body.cut(holes_vertical)

    return body

result = build()
