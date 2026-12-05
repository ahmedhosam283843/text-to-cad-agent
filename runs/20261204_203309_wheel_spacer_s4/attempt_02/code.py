import cadquery as cq
import math

PARAMS = {
    "disc_diameter": 150,
    "disc_thickness": 20,
    "center_bore_diameter": 65,
    "bolt_hole_diameter": 15,
    "bolt_circle_diameter": 129,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    D, T, B, BH, BC = p["disc_diameter"], p["disc_thickness"], p["center_bore_diameter"], p["bolt_hole_diameter"], p["bolt_circle_diameter"]
    R, BR, BH_R = D / 2, BC / 2, BH / 2

    # Create the disc
    disc = cq.Workplane("XY").circle(R).extrude(T)

    # Create the center bore
    center_bore = cq.Workplane("XY").circle(BR).extrude(T)
    disc = disc.cut(center_bore)

    # Create the bolt holes
    bolt_points = circle_points(BC, 5)
    bolt_holes = cq.Workplane("XY").pushPoints(bolt_points).circle(BH_R).extrude(T)
    disc = disc.cut(bolt_holes)

    # Add the central hole
    central_hole = cq.Workplane("XY").circle(BR).extrude(T)
    disc = disc.cut(central_hole)

    return disc

result = build()
