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
    D = p["disc_diameter"]
    T = p["disc_thickness"]
    B = p["center_bore_diameter"]
    H = p["bolt_hole_diameter"]
    C = p["bolt_circle_diameter"]

    # Create the disc with a central bore
    disc = cq.Workplane("XY").circle(D / 2).extrude(T)
    bore = cq.Workplane("XY").circle(B / 2).extrude(T)
    body = disc.cut(bore)

    # Create the bolt holes
    bolt_points = circle_points(C / 2, 5)
    bolt_holes = [cq.Workplane("XY").translate((x, y, 0)).circle(H / 2).extrude(T) for x, y in bolt_points]
    for hole in bolt_holes:
        body = body.cut(hole)

    # Drill the holes through the body
    body = drill(body, H, bolt_points, "Z")
    body = drill(body, B, [(0, 0)], "Z")

    return body

result = build()
