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
    # Create the disc
    disc = cq.Workplane("XY").circle(D / 2).extrude(T)
    # Create the center bore
    center_bore = cq.Workplane("XY").circle(B / 2).extrude(T)
    # Create the bolt holes
    bolt_holes = cq.Workplane("XY").circle(BH / 2).extrude(T)
    bolt_points = circle_points(BC, 5)
    for point in bolt_points:
        disc = disc.cut(bolt_holes.translate(point))
    # Combine the disc, center bore, and bolt holes
    body = disc.cut(center_bore)
    # Drill the holes through the body
    body = drill(body, BH, bolt_points, "Z")
    return body

result = build()
