import cadquery as cq
import math

PARAMS = {
    "diameter": 150,
    "thickness": 20,
    "center_bore_diameter": 65,
    "bolt_hole_diameter": 15,
    "bolt_hole_radius": 45,
    "bolt_hole_count": 5,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # read parameters
    d = p["diameter"]
    t = p["thickness"]
    cb_d = p["center_bore_diameter"]
    bh_d = p["bolt_hole_diameter"]
    bh_r = p["bolt_hole_radius"]
    bh_n = p["bolt_hole_count"]

    # base disc: centered on origin, XY plane
    body = cq.Workplane("XY").circle(d / 2).extrude(t)

    # center bore
    body = drill(body, cb_d, [(0, 0)], "Z")

    # bolt holes: equally spaced on circle of diameter 2*bh_r
    bolt_points = circle_points(2 * bh_r, bh_n)
    body = drill(body, bh_d, bolt_points, "Z")

    return body

result = build()
