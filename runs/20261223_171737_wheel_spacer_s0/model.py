import cadquery as cq
import math

PARAMS = {
    "outer_diameter_mm": 150,
    "thickness_mm": 20,
    "center_bore_diameter_mm": 65,
    "bolt_hole_diameter_mm": 15,
    "bolt_hole_count": 5,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # read parameters
    outer_d = p["outer_diameter_mm"]
    thick = p["thickness_mm"]
    center_bore_d = p["center_bore_diameter_mm"]
    bolt_d = p["bolt_hole_diameter_mm"]
    bolt_n = p["bolt_hole_count"]

    # base disc
    body = (
        cq.Workplane("XY")
        .circle(outer_d / 2)
        .extrude(thick)
    )

    # central bore
    body = (
        body
        .faces(">Z")
        .workplane()
        .circle(center_bore_d / 2)
        .cutThruAll()
    )

    # bolt hole positions – evenly spaced on a circle that keeps a minimum ligament of 3 mm
    min_ligament = 3.0
    bolt_radius = outer_d / 2 - min_ligament - bolt_d / 2
    bolt_circle_d = bolt_radius * 2
    bolt_points = circle_points(bolt_circle_d, bolt_n, center=(0, 0))

    # drill bolt holes
    body = drill(body, bolt_d, bolt_points, "Z")

    return body

result = build()
