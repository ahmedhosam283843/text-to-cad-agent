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
    T = p["plate_thickness"]
    H = p["horizontal_leg_length"]
    V = p["vertical_leg_length"]
    W = p["leg_width"]
    D = p["hole_diameter"]

    # Create the base plate
    base = cq.Workplane("XY").box(H, W, T, centered=False)

    # Create the vertical leg
    vertical_leg = cq.Workplane("YZ").box(V, W, T, centered=False)
    vertical_leg = vertical_leg.translate((H, 0, 0))

    # Create the horizontal leg
    horizontal_leg = cq.Workplane("XZ").box(H, W, T, centered=False)
    horizontal_leg = horizontal_leg.translate((0, W, 0))

    # Combine the base and legs
    body = base.union(vertical_leg).union(horizontal_leg)

    # Create the holes
    def create_holes(leg, center, radius):
        points = circle_points(radius, 8, center)
        return drill(leg, D, points, "Z")

    # Holes in the horizontal leg
    horizontal_leg_holes = create_holes(horizontal_leg, (H / 2, W / 2, T / 2), 10)
    body = body.union(horizontal_leg_holes)

    # Holes in the vertical leg
    vertical_leg_holes = create_holes(vertical_leg, (H, W / 2, T / 2), 10)
    body = body.union(vertical_leg_holes)

    return body

result = build()
