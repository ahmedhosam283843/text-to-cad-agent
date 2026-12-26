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
    OD = p["outer_diameter_mm"]
    T = p["thickness_mm"]
    CB_D = p["center_bore_diameter_mm"]
    BH_D = p["bolt_hole_diameter_mm"]
    BH_N = p["bolt_hole_count"]

    # base disc
    body = (
        cq.Workplane("XY")
        .circle(OD / 2)
        .extrude(T)
    )

    # central bore
    body = body.cut(
        cq.Workplane("XY")
        .circle(CB_D / 2)
        .extrude(T + 1)  # +1 to ensure full cut through
    )

    # bolt holes: distribute around circle with margin >=3 mm
    margin = 3.0
    radius_for_holes = OD / 2 - margin - BH_D / 2
    # circle_points expects diameter of circle of points
    points = circle_points(radius_for_holes * 2, BH_N)

    # drill holes
    body = drill(body, BH_D, points, "Z")

    return body

result = build()
