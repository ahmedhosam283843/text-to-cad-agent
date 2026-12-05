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
    # base: corner at the origin -> spans x 0..L, y 0..W, z 0..T
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    # horizontal leg: overlaps the base by 1 mm so the union is ONE solid
    horizontal_leg = (cq.Workplane("XY").box(L, p["leg_width"], T + 1, centered=False)
                      .translate((0, 0, T - 1)))
    # vertical leg: overlaps the base by 1 mm so the union is ONE solid
    vertical_leg = (cq.Workplane("XY").box(p["leg_width"], W, T + 1, centered=False)
                      .translate((L - p["leg_width"], 0, T - 1)))
    body = base.union(horizontal_leg).union(vertical_leg)
    # holes last, with drill(): vertical holes at (x, y) points, the rib hole along Y at an (x, z) point
    h = p["hole_diameter"] / 2
    # horizontal leg holes
    body = drill(body, p["hole_diameter"], circle_points(20, 2), "Z")
    # vertical leg holes
    body = drill(body, p["hole_diameter"], circle_points(20, 2), "Z")
    return body

result = build()
