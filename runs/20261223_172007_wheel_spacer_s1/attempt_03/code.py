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
        .cutBlind(-thick)  # cut through the whole thickness
    )

    # bolt hole positions – circle of diameter 90 mm (radius 45 mm)
    bolt_radius = 45.0
    bolt_points = circle_points(bolt_radius * 2, bolt_n)

    # drill bolt holes through the whole thickness
    body = drill(body, bolt_d, bolt_points, "Z")

    return body

result = build()
